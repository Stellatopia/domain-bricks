#!/usr/bin/env python3
"""Verification probe for the DB-F51 local development environment (F51-01..06).

Run with any Python 3 interpreter after setup.sh install:

    python3 verify.py              # F51-01..04 and F51-06; F51-05 is NOT TESTED (exit 2)
    python3 verify.py --lifecycle  # also stop and start the cluster for F51-05

The controller uses only the standard library. Database work for an
environment runs in that product's virtual environment (worker mode), so every
connection is made by the product interpreter, configuration and driver.
Credentials are read from the passfiles under F51_HOME and never printed.

F51-03 to F51-05 create and remove fixtures in the four delivered databases and
therefore run only when those databases are empty. Exit status is 0 when every
check passed, 1 when a check failed and 2 when none failed but a required
check was not executed.
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

F51_HOME = Path(
    os.environ.get("F51_HOME")
    or Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "stellatopia-f51"
)
PG_PORT = int(os.environ.get("PG_PORT", "5432"))
ENVIRONMENTS = (
    "lore_library_dev",
    "lore_library_test",
    "ai_compose_kit_dev",
    "ai_compose_kit_test",
)
SETUP = Path(__file__).with_name("setup.sh")
PG_BIN = F51_HOME / "pg" / "app" / "bin"
PG_RUN = F51_HOME / "pg" / "run"
PG_DATA = F51_HOME / "pg" / "data"
PG_HOST_LIBS = F51_HOME / "pg" / "root" / "usr" / "lib" / "x86_64-linux-gnu"
PG_LIBS = F51_HOME / "pg" / "app" / "lib"
CONNECT_TIMEOUT_SECONDS = 5
DENIED = "42501"  # insufficient_privilege
# Classes of a rejected connection attempt, recognized by the message the
# server or libpq returns: the psycopg driver does not expose the SQLSTATE of
# a connection-time rejection.
CONNECT_DENIED = "database_connect_denied"
CREDENTIALS_REJECTED = "credentials_rejected"
SERVER_UNAVAILABLE = "server_unavailable"
REJECTIONS = (
    (CONNECT_DENIED, "permission denied for database"),
    (CREDENTIALS_REJECTED, "password authentication failed"),
    (CREDENTIALS_REJECTED, "no password supplied"),
    (SERVER_UNAVAILABLE, "connection refused"),
    (SERVER_UNAVAILABLE, "timeout expired"),
    (SERVER_UNAVAILABLE, "could not connect"),
)
_UID = os.getuid()
CGROUP_EVENTS = Path(
    f"/sys/fs/cgroup/user.slice/user-{_UID}.slice/user@{_UID}.service/memory.events"
)


def product_of(environment):
    return environment.rsplit("_", 1)[0]


def venv_python(environment):
    return F51_HOME / "venvs" / product_of(environment) / "bin" / "python"


# --- worker: runs inside a product virtual environment ---------------------


def load_config(environment):
    config = {}
    for line in (F51_HOME / "config" / f"{environment}.env").read_text().splitlines():
        if line and not line.startswith("#"):
            key, _, value = line.partition("=")
            config[key] = value
    return config


def read_password(config):
    # Extract the generated single-entry credential for negative tests.
    # Cross-database attempts must authenticate before CONNECT is denied.
    line = Path(config["PGPASSFILE"]).read_text().strip()
    fields = re.split(r"(?<!\\):", line, maxsplit=4)
    return fields[4].replace("\\:", ":").replace("\\\\", "\\")


def connection_parameters(config, password, dbname=None):
    return {
        "host": config["PGHOST"],
        "port": int(config["PGPORT"]),
        "dbname": dbname or config["PGDATABASE"],
        "user": config["PGUSER"],
        "password": password,
        "connect_timeout": CONNECT_TIMEOUT_SECONDS,
    }


def consumer_parameters(config):
    """Use the same native passfile selection as the documented consumer."""
    passfile = Path(config["PGPASSFILE"])
    if (
        not passfile.is_file()
        or passfile.parent.stat().st_mode & 0o777 != 0o700
        or passfile.stat().st_mode & 0o777 != 0o600
    ):
        raise ValueError("runtime passfile requires a 0700 directory and a 0600 file")
    parameters = connection_parameters(config, None)
    del parameters["password"]
    parameters["passfile"] = str(passfile)
    return parameters


def connect(config, password, dbname=None, autocommit=False):
    import psycopg

    return psycopg.connect(
        **connection_parameters(config, password, dbname),
        options="-c statement_timeout=5000",
        autocommit=autocommit,
    )


def describe_failure(error):
    return {
        "sqlstate": getattr(error, "sqlstate", None),
        "error": type(error).__name__,
        "message": " ".join(str(error).split()),
    }


def attempt(config, password, dbname=None):
    """Connect once; return None on success or the rejection with its class.
    An unrecognized message is classed "unclassified" and fails the check."""
    import psycopg

    try:
        with connect(config, password, dbname):
            return None
    except psycopg.Error as error:
        failure = describe_failure(error)
        failure["rejected_as"] = "unclassified"
        for kind, fragment in REJECTIONS:
            if fragment in failure["message"].lower():
                failure["rejected_as"] = kind
        return failure


def identity(config):
    import psycopg

    with psycopg.connect(
        **consumer_parameters(config), options="-c statement_timeout=5000"
    ) as conn:
        row = conn.execute(
            """
            SELECT current_database(), current_user, current_schema(), version(),
                   current_setting('server_encoding'), current_setting('TimeZone'),
                   current_setting('transaction_isolation'),
                   (SELECT array[rolsuper, rolcreatedb, rolcreaterole, rolreplication,
                                  rolbypassrls]::text[]
                      FROM pg_roles WHERE rolname = current_user),
                   (SELECT count(*) FROM pg_auth_members
                       WHERE member = (SELECT oid FROM pg_roles
                                       WHERE rolname = current_user))
            """
        ).fetchone()
    return dict(
        zip(
            (
                "database",
                "user",
                "schema",
                "version",
                "server_encoding",
                "timezone",
                "transaction_isolation",
                "role_authorities",
                "role_memberships",
            ),
            row,
            strict=True,
        )
    )


def read_write(config, password, run_id):
    """Insert, read, update and delete through parameterized statements,
    committing and reconnecting before each observed state."""
    marker_prefix = f"f51-{run_id}"
    table = f"public.f51_rw_{run_id}"

    def reconnect():
        return connect(config, password)

    with reconnect() as conn:
        inserted_id, created_at = conn.execute(
            f"INSERT INTO {table} (marker) VALUES (%s) RETURNING id, created_at",
            (f"{marker_prefix}-inserted",),
        ).fetchone()
        conn.commit()
    with reconnect() as conn:
        observed = conn.execute(
            f"SELECT marker, created_at FROM {table} WHERE id = %s", (inserted_id,)
        ).fetchone()
    with reconnect() as conn:
        conn.execute(
            f"UPDATE {table} SET marker = %s WHERE id = %s",
            (f"{marker_prefix}-updated", inserted_id),
        )
        conn.commit()
    with reconnect() as conn:
        updated = conn.execute(
            f"SELECT marker FROM {table} WHERE id = %s", (inserted_id,)
        ).fetchone()[0]
    with reconnect() as conn:
        conn.execute(
            f"DELETE FROM {table} WHERE id = %s AND marker = %s",
            (inserted_id, updated),
        )
        conn.commit()
    with reconnect() as conn:
        remaining = conn.execute(
            f"SELECT count(*) FROM {table} WHERE id = %s", (inserted_id,)
        ).fetchone()[0]
    return {
        "inserted_id": inserted_id,
        "observed_after_commit": observed[0],
        "created_at_tz_aware": observed[1].tzinfo is not None,
        "observed_after_update": updated,
        "remaining_after_delete": remaining,
    }


def forbidden_statements(config, password, run_id):
    """Each statement MUST fail with insufficient privilege; the connection
    uses autocommit because CREATE DATABASE cannot run in a transaction. Every
    object name carries the run identifier so that cleanup can remove exactly
    what an unexpectedly successful statement created."""
    import psycopg

    outcome = {}
    statements = {
        "create_database": f"CREATE DATABASE f51_forbidden_{run_id}_db",
        "create_role": f"CREATE ROLE f51_forbidden_{run_id}",
        "create_schema": f"CREATE SCHEMA f51_forbidden_{run_id}",
        "create_table": f"CREATE TABLE public.f51_forbidden_{run_id} (id integer)",
        "create_temp_table": f"CREATE TEMP TABLE f51_forbidden_{run_id} (id integer)",
        "read_admin_schema": f"SELECT count(*) FROM f51_admin_{run_id}.f51_guard_{run_id}",
    }
    with connect(config, password, autocommit=True) as conn:
        for name, statement in statements.items():
            try:
                conn.execute(statement)
                outcome[name] = {"outcome": "succeeded"}
            except psycopg.Error as error:
                outcome[name] = describe_failure(error)
    outcome["connect_maintenance_database"] = attempt(config, password, "postgres")
    return outcome


def read_persisted(config, password, run_id):
    with connect(config, password) as conn:
        return conn.execute(
            f"SELECT marker FROM public.f51_persist_{run_id} WHERE run_id = %s",
            (run_id,),
        ).fetchone()[0]


def worker(args):
    run_id = args.run_id
    if not re.fullmatch(r"[0-9a-f]{12}", run_id):
        raise ValueError("run id must be 12 lowercase hex digits")
    config = load_config(args.environment)
    password = read_password(config)
    result = {}
    try:
        if args.operation == "identity":
            result = identity(config)
        elif args.operation == "connect":
            result = {"failure": attempt(config, password)}
        elif args.operation == "cross":
            result = {"failure": attempt(config, password, args.target)}
        elif args.operation == "bad_credentials":
            result = {
                "wrong_password": attempt(config, "not-the-password"),
                "missing_password": attempt(config, None),
            }
        elif args.operation == "read_write":
            result = read_write(config, password, run_id)
        elif args.operation == "forbidden":
            result = forbidden_statements(config, password, run_id)
        elif args.operation == "persisted":
            result = {"marker": read_persisted(config, password, run_id)}
        else:
            raise ValueError(f"unknown operation {args.operation}")
    except Exception as error:  # reported as a failed check by the controller
        result = {"error": describe_failure(error)}
    text = json.dumps(result)
    print(text.replace(password, "***"))
    return 0


# --- controller -------------------------------------------------------------


PASS, FAIL, NOT_TESTED = "PASS", "FAIL", "NOT TESTED"


class Report:
    def __init__(self):
        self.checks = []
        self.scenario = "F51-01"

    def _record(self, scenario, state, name, detail):
        self.checks.append((scenario, state))
        print(f"{scenario} {name}: {state} ({detail})")

    def check(self, scenario, name, ok, detail):
        self._record(scenario, PASS if ok else FAIL, name, detail)

    def not_tested(self, scenario, name, reason):
        """A required check that could not be executed (not an observed
        failure)."""
        self._record(scenario, NOT_TESTED, name, f"not executed: {reason}")

    def failures(self):
        return [check for check in self.checks if check[1] == FAIL]

    def untested(self):
        return [check for check in self.checks if check[1] == NOT_TESTED]


def local_env():
    env = dict(os.environ)
    libs = f"{PG_LIBS}:{PG_HOST_LIBS}"
    env["LD_LIBRARY_PATH"] = (
        f"{libs}:{env['LD_LIBRARY_PATH']}" if env.get("LD_LIBRARY_PATH") else libs
    )
    return env


def admin(sql, dbname="postgres"):
    """Run SQL as the bootstrap superuser over the local socket."""
    result = subprocess.run(
        [
            str(PG_BIN / "psql"),
            "-X",
            "-h",
            str(PG_RUN),
            "-p",
            str(PG_PORT),
            "-U",
            "postgres",
            "-v",
            "ON_ERROR_STOP=1",
            "-At",
            "-d",
            dbname,
        ],
        input=sql,
        text=True,
        capture_output=True,
        timeout=60,
        env=local_env(),
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def run(command, timeout):
    """Run a local command; return (exit code, combined output) or (None, the
    error) when it could not run or did not finish in time."""
    try:
        result = subprocess.run(
            command, text=True, capture_output=True, timeout=timeout, env=local_env()
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, " ".join(str(error).split())
    return result.returncode, " ".join((result.stdout + result.stderr).split())


def lifecycle(action):
    return run([str(SETUP), action], 120)


def is_ready():
    code, text = run(
        [str(PG_BIN / "pg_isready"), "-h", "127.0.0.1", "-p", str(PG_PORT), "-t", "5"], 15
    )
    return (code if code is not None else 127), text


def run_worker(environment, operation, run_id, target=None):
    command = [
        str(venv_python(environment)),
        str(Path(__file__).resolve()),
        "--worker",
        operation,
        environment,
        run_id,
    ]
    if target:
        command.append(target)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    try:
        result = subprocess.run(command, text=True, capture_output=True, timeout=60, env=env)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"error": {"message": " ".join(str(error).split())}}
    if result.returncode != 0:
        tail = " ".join(result.stderr.strip().splitlines()[-1:]) if result.stderr else ""
        return {"error": {"message": f"worker exit {result.returncode}: {tail}"}}
    return json.loads(result.stdout.strip().splitlines()[-1])


def rejected_as(failure, kind, fragment):
    """A rejection of the intended class, not a credential, availability or
    unrelated failure."""
    return (
        failure is not None
        and failure.get("rejected_as") == kind
        and fragment in failure.get("message", "").lower()
    )


def denied_by_sqlstate(failure, fragment):
    return (
        failure is not None
        and failure.get("sqlstate") == DENIED
        and fragment in failure.get("message", "")
    )


def directory_bytes(path):
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def server_rss_mib():
    """Resident memory of the postmaster and its child processes."""
    pid_file = PG_DATA / "postmaster.pid"
    if not pid_file.exists():
        return 0
    postmaster = pid_file.read_text().splitlines()[0]
    total = 0
    for process in Path("/proc").iterdir():
        if not process.name.isdigit():
            continue
        try:
            # Fields after the command: state, parent pid, ... (rss is 22nd).
            fields = (process / "stat").read_text().rsplit(") ", 1)[1].split()
            if process.name == postmaster or fields[1] == postmaster:
                total += int(fields[19]) * os.sysconf("SC_PAGE_SIZE")
        except (OSError, IndexError):
            continue  # the process exited while being inspected
    return round(total / 2**20, 1)


def resources():
    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in ("MemAvailable", "SwapFree"):
            info[f"{key.lower()}_mib"] = int(value.split()[0]) // 1024
    location = F51_HOME
    while not location.exists():
        location = location.parent
    info["f51_disk_free_gib"] = round(shutil.disk_usage(location).free / 2**30, 1)
    info["cluster_data_mib"] = round(directory_bytes(PG_DATA) / 2**20, 1)
    info["postgres_server_rss_mib"] = server_rss_mib()
    events = {}
    if CGROUP_EVENTS.exists():
        events = dict(line.split() for line in CGROUP_EVENTS.read_text().splitlines())
    info["user_cgroup_oom_kill"] = int(events.get("oom_kill", -1))
    return info


def interpreter_facts(product):
    code = (
        "import json, platform, sys, psycopg, psycopg.pq as pq; "
        "print(json.dumps({'python': platform.python_version(), "
        "'prefix': sys.prefix, 'psycopg': psycopg.__version__, "
        "'libpq': pq.__build_version__, 'libpq_driver': pq.__impl__}))"
    )
    python = venv_python(f"{product}_dev")
    if not python.exists():
        return None
    result = subprocess.run([str(python), "-c", code], text=True, capture_output=True, timeout=60)
    if result.returncode != 0:
        return {"error": " ".join(result.stderr.split())[-200:]}
    return json.loads(result.stdout)


def user_objects(environment):
    """Relations outside system schemas and user schemas in one delivered
    database; '0|1' means it holds nothing but the schema public."""
    return admin(
        "SELECT (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "         WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') "
        "           AND c.relkind IN ('r', 'v', 'm', 'p', 'S')), "
        "       (SELECT count(*) FROM pg_namespace "
        "         WHERE nspname NOT LIKE 'pg\\_%' AND nspname <> 'information_schema');",
        environment,
    )


def other_client_connections():
    return admin(
        "SELECT count(*) FROM pg_stat_activity "
        "WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()"
    )


def cleanup(run_id):
    """Remove every object the probe may have created in this run, including
    what an unexpectedly successful forbidden statement left behind. Returns
    the errors of statements that failed; other objects are never touched."""
    errors = []
    in_database = (
        f"DROP TABLE IF EXISTS public.f51_rw_{run_id};\n"
        f"DROP TABLE IF EXISTS public.f51_persist_{run_id};\n"
        f"DROP TABLE IF EXISTS public.f51_forbidden_{run_id};\n"
        f"DROP SCHEMA IF EXISTS f51_admin_{run_id} CASCADE;\n"
        f"DROP SCHEMA IF EXISTS f51_forbidden_{run_id} CASCADE;\n"
    )
    in_cluster = (
        f"DROP DATABASE IF EXISTS f51_forbidden_{run_id}_db;\n"
        f"DROP ROLE IF EXISTS f51_forbidden_{run_id};\n"
    )
    targets = [(environment, in_database) for environment in ENVIRONMENTS]
    targets.append(("postgres", in_cluster))
    for database, sql in targets:
        try:
            admin(sql, database)
        except RuntimeError as error:
            errors.append(f"{database}: {' '.join(str(error).split())}")
    return errors


def check_identities(report, run_id):
    """Each configured runtime login authenticates, reaches its own database
    as itself and holds no privileged role attribute."""
    for environment in ENVIRONMENTS:
        result = run_worker(environment, "identity", run_id)
        ok = (
            "error" not in result
            and result["database"] == environment
            and result["user"] == environment
            and result["schema"] == "public"
            and result["server_encoding"] == "UTF8"
            and result["role_authorities"] == ["false"] * 5
            and result["role_memberships"] == 0
        )
        report.check("F51-02", f"identity[{environment}]", ok, json.dumps(result, sort_keys=True))


def check_cross_denials(report, scenario, name, run_id):
    """Every directed cross-database connection with a runtime credential is
    rejected for lack of CONNECT."""
    for login in ENVIRONMENTS:
        for target in ENVIRONMENTS:
            if login == target:
                continue
            failure = run_worker(login, "cross", run_id, target).get("failure")
            report.check(
                scenario,
                f"{name}[{login} -> {target}]",
                rejected_as(failure, CONNECT_DENIED, f'permission denied for database "{target}"'),
                json.dumps(failure),
            )


def login_checks():
    """Readiness check for setup.sh install: the configured runtime
    credentials work and the isolation contract holds. Creates nothing."""
    report = Report()
    run_id = "0" * 12  # identity and cross attempts do not name any object
    check_identities(report, run_id)
    check_cross_denials(report, "F51-04", "cross", run_id)
    failures = len(report.failures())
    print(f"LOGIN_CHECKS: passed={len(report.checks) - failures} failed={failures}")
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--lifecycle",
        action="store_true",
        help="stop and start the delivered cluster for F51-05; "
        "requires an authorized lifecycle window",
    )
    parser.add_argument(
        "--logins",
        action="store_true",
        help="only check that each runtime credential works and cross-database access is denied",
    )
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    parser.add_argument("worker_args", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return worker(
            argparse.Namespace(
                operation=args.worker,
                environment=args.worker_args[0],
                run_id=args.worker_args[1],
                target=args.worker_args[2] if len(args.worker_args) > 2 else None,
            )
        )
    if args.logins:
        return login_checks()

    started = time.monotonic()
    before = resources()
    report = Report()
    run_id = uuid.uuid4().hex[:12]
    print(f"run_id={run_id} python_controller={platform.python_version()} f51_home={F51_HOME}")
    print(f"resources_before={json.dumps(before, sort_keys=True)}")
    server_available = False

    # F51-01 Toolchain and isolated environments
    step = time.monotonic()
    uv = shutil.which("uv")
    uv_version = (
        subprocess.run([uv, "--version"], text=True, capture_output=True, timeout=15).stdout.strip()
        if uv
        else "uv not found on PATH"
    )
    _, psql_version = run([str(PG_BIN / "psql"), "--version"], 15)
    facts = {product: interpreter_facts(product) for product in ("lore_library", "ai_compose_kit")}
    ready = uv is not None and all(isinstance(f, dict) and "python" in f for f in facts.values())
    if ready:
        prefixes = [facts[p]["prefix"] for p in facts]
        isolated = len(set(prefixes)) == 2 and all(
            Path(prefix) == F51_HOME / "venvs" / product
            for prefix, product in zip(prefixes, facts, strict=True)
        )
        same_tools = (
            len({(f["psycopg"], f["libpq"], f["libpq_driver"]) for f in facts.values()}) == 1
        )
        report.check(
            "F51-01",
            "toolchain_and_isolated_environments",
            isolated and same_tools,
            f"{uv_version}; psql: {psql_version}; " + json.dumps(facts, sort_keys=True),
        )
    else:
        report.check(
            "F51-01",
            "toolchain_and_isolated_environments",
            False,
            f"{uv_version}; psql: {psql_version}; venv facts {json.dumps(facts)}",
        )
    print(f"F51-01 elapsed_seconds={time.monotonic() - step:.2f}")

    # F51-02 Startup/connection
    step = time.monotonic()
    ready_code, ready_text = is_ready()
    if ready_code == 0:
        server_available = True
        try:
            server = admin(
                "SELECT version(), current_setting('data_checksums'), "
                "pg_size_pretty(pg_database_size(current_database()))"
            )
        except RuntimeError as error:
            server_available = False
            report.check("F51-02", "server_identity", False, str(error))
        if server_available:
            settings = admin(
                "SELECT string_agg(name || '=' || setting, ', ' ORDER BY name) FROM pg_settings "
                "WHERE name IN ('listen_addresses', 'port', 'shared_buffers', 'max_connections', "
                "'jit', 'data_checksums', 'server_version', 'server_encoding', 'TimeZone', "
                "'lc_collate')"
            )
            report.check(
                "F51-02",
                "service_ready",
                "listen_addresses=127.0.0.1" in settings.split(", "),
                f"pg_isready: {ready_text}; {server}; {settings}",
            )
            secrets_dir = F51_HOME / "secrets"
            passfile_modes = {
                path.name: oct(path.stat().st_mode & 0o777) for path in secrets_dir.iterdir()
            }
            report.check(
                "F51-02",
                "secrets_permission_restricted",
                secrets_dir.stat().st_mode & 0o777 == 0o700
                and set(passfile_modes.values()) == {"0o600"},
                f"secrets directory mode {oct(secrets_dir.stat().st_mode & 0o777)}, "
                f"passfiles {json.dumps(passfile_modes, sort_keys=True)}",
            )
            check_identities(report, run_id)
            # Catalog view of the delivered grants. The effective behavior is
            # exercised by the connection attempts in F51-04.
            for environment in ENVIRONMENTS:
                grants = admin(
                    f"SELECT has_database_privilege('{environment}', current_database(), "
                    f"'CONNECT'), "
                    f"has_database_privilege('{environment}', current_database(), 'TEMP'), "
                    f"has_schema_privilege('{environment}', 'public', 'USAGE'), "
                    f"has_schema_privilege('{environment}', 'public', 'CREATE'), "
                    "has_database_privilege('public', current_database(), 'CONNECT'), "
                    "has_schema_privilege('public', 'public', 'USAGE'), "
                    "(SELECT count(*) FROM pg_roles r WHERE r.rolname <> '" + environment + "' "
                    "   AND has_database_privilege(r.oid, current_database(), 'CONNECT')), "
                    "(SELECT count(*) FROM pg_default_acl);",
                    environment,
                )
                report.check(
                    "F51-02",
                    f"catalog_grants[{environment}]",
                    grants == "t|f|t|f|f|f|1|1",
                    "connect,temp,schema_usage,schema_create,PUBLIC_connect,PUBLIC_schema_usage,"
                    f"other_connect_roles,default_acl_entries={grants}",
                )
    else:
        report.check("F51-02", "service_ready", False, f"pg_isready: {ready_text}")
    print(f"F51-02 elapsed_seconds={time.monotonic() - step:.2f}")
    if not server_available:
        for scenario in ("F51-03", "F51-04", "F51-05", "F51-06"):
            report.not_tested(scenario, "all", "PostgreSQL service is not available")
    else:
        # F51-03 to F51-05 create fixtures in the four delivered databases and
        # F51-05 stops the cluster, so they run only in an empty environment:
        # a consumer's tables or connections must not be touched or disturbed.
        # Cleanup removes only objects named after this run, on every path.
        report.scenario = "F51-03"
        cleanup_errors = []
        mutated = False
        stopped = False
        try:
            objects = {environment: user_objects(environment) for environment in ENVIRONMENTS}
            mutated = set(objects.values()) == {"0|1"}
            report.check(
                "F51-03",
                "empty_environment_precondition",
                mutated,
                f"user relations|user schemas per database {json.dumps(objects, sort_keys=True)}; "
                "expected 0|1 (schema public only). F51-03 to F51-05 need an authorized empty "
                "environment and did not run otherwise",
            )
            if not mutated:
                for scenario in ("F51-04", "F51-05"):
                    report.not_tested(scenario, "all", "empty_environment_precondition failed")
            if mutated:
                # F51-03 Read/write
                step = time.monotonic()
                fixture = (
                    f"CREATE SCHEMA f51_admin_{run_id};\n"
                    f"CREATE TABLE f51_admin_{run_id}.f51_guard_{run_id} (marker text);\n"
                    f"CREATE TABLE public.f51_rw_{run_id} (\n"
                    "    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,\n"
                    "    marker text NOT NULL,\n"
                    "    created_at timestamptz NOT NULL DEFAULT now());\n"
                    f"CREATE TABLE public.f51_persist_{run_id} (\n"
                    "    run_id text PRIMARY KEY, marker text NOT NULL);\n"
                    f"INSERT INTO public.f51_persist_{run_id} VALUES ('{run_id}', "
                    f"'f51-{run_id}-persisted');\n"
                )
                for environment in ENVIRONMENTS:
                    try:
                        admin(fixture, environment)
                    except RuntimeError as error:
                        report.check("F51-03", f"fixture[{environment}]", False, str(error))
                        continue
                    result = run_worker(environment, "read_write", run_id)
                    prefix = f"f51-{run_id}"
                    ok = (
                        "error" not in result
                        and result["observed_after_commit"] == f"{prefix}-inserted"
                        and result["created_at_tz_aware"] is True
                        and result["observed_after_update"] == f"{prefix}-updated"
                        and result["remaining_after_delete"] == 0
                    )
                    report.check(
                        "F51-03",
                        f"python_driver_read_write[{environment}]",
                        ok,
                        json.dumps(result, sort_keys=True),
                    )
                print(f"F51-03 elapsed_seconds={time.monotonic() - step:.2f}")

                # F51-04 Isolation and negative behavior
                report.scenario = "F51-04"
                step = time.monotonic()
                check_cross_denials(report, "F51-04", "cross", run_id)
                for environment in ENVIRONMENTS:
                    result = run_worker(environment, "bad_credentials", run_id)
                    if "error" in result:
                        report.check(
                            "F51-04", f"bad_credentials[{environment}]", False, json.dumps(result)
                        )
                        continue
                    report.check(
                        "F51-04",
                        f"bad_credentials[{environment}]",
                        rejected_as(
                            result["wrong_password"],
                            CREDENTIALS_REJECTED,
                            "password authentication failed",
                        )
                        and rejected_as(
                            result["missing_password"], CREDENTIALS_REJECTED, "no password supplied"
                        ),
                        json.dumps(result),
                    )
                for environment in ENVIRONMENTS:
                    result = run_worker(environment, "forbidden", run_id)
                    if "error" in result:
                        report.check(
                            "F51-04", f"forbidden[{environment}]", False, json.dumps(result)
                        )
                        continue
                    ok = rejected_as(
                        result["connect_maintenance_database"],
                        CONNECT_DENIED,
                        'permission denied for database "postgres"',
                    ) and all(
                        denied_by_sqlstate(failure, "permission denied")
                        for name, failure in result.items()
                        if name != "connect_maintenance_database"
                    )
                    report.check(
                        "F51-04",
                        f"forbidden[{environment}]",
                        ok,
                        json.dumps(result, sort_keys=True),
                    )
                print(f"F51-04 elapsed_seconds={time.monotonic() - step:.2f}")

                # F51-05 Stop/start and persistence (explicitly requested only)
                report.scenario = "F51-05"
                step = time.monotonic()
                if not args.lifecycle:
                    report.not_tested(
                        "F51-05",
                        "stop_start",
                        "--lifecycle not requested: F51-05 stops and starts the delivered "
                        "cluster and needs an authorized lifecycle window",
                    )
                elif report.failures():
                    report.not_tested(
                        "F51-05", "stop_start", "earlier checks failed; the cluster is left running"
                    )
                elif other_client_connections() != "0":
                    report.not_tested(
                        "F51-05",
                        "stop_start",
                        f"{other_client_connections()} other client connection(s) are active",
                    )
                else:
                    code, text = lifecycle("stop")
                    stopped = code == 0
                    report.check("F51-05", "stop", stopped, text)
                    ready_code, ready_text = is_ready()
                    offline = all(
                        (failure := run_worker(e, "connect", run_id).get("failure"))
                        and failure.get("rejected_as") == SERVER_UNAVAILABLE
                        for e in ENVIRONMENTS
                    )
                    report.check(
                        "F51-05",
                        "no_connections_accepted_while_stopped",
                        ready_code != 0 and offline,
                        f"pg_isready exit={ready_code} ({ready_text}); "
                        + json.dumps(run_worker(ENVIRONMENTS[0], "connect", run_id)),
                    )
                    code, text = lifecycle("start")
                    report.check("F51-05", "start", code == 0, text)
                    for environment in ENVIRONMENTS:
                        result = run_worker(environment, "connect", run_id)
                        report.check(
                            "F51-05",
                            f"own_database_after_start[{environment}]",
                            "failure" in result and result["failure"] is None,
                            json.dumps(result),
                        )
                        result = run_worker(environment, "persisted", run_id)
                        report.check(
                            "F51-05",
                            f"committed_marker_survives[{environment}]",
                            result.get("marker") == f"f51-{run_id}-persisted",
                            json.dumps(result),
                        )
                    check_cross_denials(report, "F51-05", "cross_denied_after_start", run_id)
                print(f"F51-05 elapsed_seconds={time.monotonic() - step:.2f}")
        except Exception as error:
            report.check(
                report.scenario,
                "probe_error",
                False,
                f"{type(error).__name__}: {' '.join(str(error).split())}",
            )
        finally:
            if stopped and is_ready()[0] != 0:
                lifecycle("start")  # an interrupted F51-05 leaves the cluster running
            if mutated:
                cleanup_errors = cleanup(run_id)

        # F51-06 Cleanup and resources
        report.scenario = "F51-06"
        step = time.monotonic()
        if not mutated:
            report.not_tested("F51-06", "cleanup", "no fixture was created")
        else:
            if cleanup_errors:
                for error in cleanup_errors:
                    report.check("F51-06", "cleanup", False, error)
            else:
                report.check(
                    "F51-06", "cleanup", True, f"objects of run {run_id} removed from all databases"
                )
            # Per database: relations and schemas named after any probe run.
            residue = {
                environment: admin(
                    "SELECT (SELECT count(*) FROM pg_class c JOIN pg_namespace n "
                    "         ON n.oid = c.relnamespace "
                    "         WHERE n.nspname LIKE 'f51\\_%' OR c.relname LIKE 'f51\\_%'),\n"
                    "       (SELECT count(*) FROM pg_namespace WHERE nspname LIKE 'f51\\_%');",
                    environment,
                )
                for environment in ENVIRONMENTS
            }
            # Cluster-wide: databases and roles a forbidden statement might have created.
            cluster_residue = admin(
                "SELECT (SELECT count(*) FROM pg_database WHERE datname LIKE 'f51\\_%'),\n"
                "       (SELECT count(*) FROM pg_roles WHERE rolname LIKE 'f51\\_%');\n"
                "SELECT string_agg(datname, ',' ORDER BY datname) FROM pg_database "
                "WHERE datname NOT LIKE 'template%';"
            ).splitlines()
            report.check(
                "F51-06",
                "no_probe_object_residue",
                set(residue.values()) == {"0|0"} and cluster_residue[0] == "0|0",
                f"per database (probe relations|probe schemas)="
                f"{json.dumps(residue, sort_keys=True)}; "
                f"probe databases|roles={cluster_residue[0]}",
            )
            report.check(
                "F51-06",
                "delivered_databases_preserved",
                set(ENVIRONMENTS) <= set(cluster_residue[1].split(",")),
                cluster_residue[1],
            )
            ready_code, ready_text = is_ready()
            report.check("F51-06", "service_available_after_cleanup", ready_code == 0, ready_text)
        print(f"F51-06 elapsed_seconds={time.monotonic() - step:.2f}")

    after = resources()
    elapsed = time.monotonic() - started
    print(
        f"resources_after={json.dumps(after, sort_keys=True)} total_elapsed_seconds={elapsed:.2f}"
    )
    counts = {}
    for scenario, state in report.checks:
        counts.setdefault(scenario, {}).setdefault(state, 0)
        counts[scenario][state] += 1
    for scenario in sorted(counts):
        states = counts[scenario]
        verdict = FAIL if states.get(FAIL) else NOT_TESTED if states.get(NOT_TESTED) else PASS
        print(
            f"SUMMARY {scenario}: {verdict} (passed={states.get(PASS, 0)} "
            f"failed={states.get(FAIL, 0)} not_tested={states.get(NOT_TESTED, 0)})"
        )
    if report.failures():
        return 1
    return 2 if report.untested() else 0


if __name__ == "__main__":
    sys.exit(main())
