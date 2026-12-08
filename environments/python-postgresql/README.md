# Python and PostgreSQL local development environment

Reproducible user-level environment for database-dependent development and tests: one PostgreSQL 16 cluster, one database and one runtime login per product and environment, and one isolated uv virtual environment per product. It is a partial delivery of DB-F51; multi-platform templates, container builds, CI assets and product dependency pins are out of scope.

| Asset | Purpose |
| --- | --- |
| `setup.sh` | Install, lifecycle and connection commands |
| `provision.sql` | Runtime logins, databases and grants (run by `setup.sh install`) |
| `probe-requirements.txt` | Hash-pinned driver for the verification probe; not a product dependency |
| `verify.py` | F51-01–06 verification probe |

## Design

PostgreSQL runs as ordinary processes of the calling user, started with `pg_ctl`. The binaries are the Ubuntu 24.04 archive packages (`postgresql-16`, `postgresql-client-16`, `libpq5`, pinned to one archive revision) downloaded with apt hash verification and unpacked under `F51_HOME`; nothing is installed system-wide and no root or container engine is needed. Their remaining shared libraries come from the base operating system.

All state is under `F51_HOME` (default `${XDG_DATA_HOME:-$HOME/.local/share}/stellatopia-f51`), outside every Git repository:

```text
F51_HOME/
├── config/<environment>.env   # non-secret connection settings, one file per environment
├── secrets/                   # mode 0700; one libpq passfile (mode 0600) per runtime login
├── pg/app/                    # bin/, lib/, share/ of the unpacked server and client
├── pg/data/                   # cluster data directory
├── pg/run/                    # local socket directory (mode 0700)
├── pg/server.log
└── venvs/<product>/           # uv virtual environment per product
```

The server listens on `127.0.0.1:PG_PORT` (default 5432) only, with `shared_buffers = 64MB`, `max_connections = 20` and JIT disabled.

## Isolation contract

| Database and runtime login | Virtual environment |
| --- | --- |
| `lore_library_dev`, `lore_library_test` | `venvs/lore_library` |
| `ai_compose_kit_dev`, `ai_compose_kit_test` | `venvs/ai_compose_kit` |

- Each runtime login authenticates with its own password (SCRAM-SHA-256 over TCP) and can connect only to its database. PUBLIC has no CONNECT or TEMP privilege on any database, including `postgres` and `template1`.
- Each runtime login has no superuser, CREATEDB, CREATEROLE, replication or BYPASSRLS authority, no role memberships, `USAGE` only on schema `public` (`search_path = public`), and row `SELECT, INSERT, UPDATE, DELETE` on tables that the migration authority creates in `public`. It cannot create schemas or tables.
- The bootstrap superuser `postgres` owns every database and schema and is the migration/admin authority. It has no password and is reachable only through the local socket in `pg/run`, which is restricted by directory permissions to the operating-system user.
- Isolation is logical. Processes running as the same operating-system user can reach the superuser socket and the passfiles.

## Prerequisites

- An unprivileged user on Ubuntu 24.04 amd64 with current apt package lists and the locale `C.UTF-8`.
- System libraries `libicu74 libxml2 libldap2 libgssapi-krb5-2 libpam0g liblz4-1 libzstd1 libssl3t64 libreadline8t64`; `setup.sh install` reports any that are missing.
- Python 3.12 and `uv` on `PATH` (official installer, `--no-modify-path`).

## Install

```bash
environments/python-postgresql/setup.sh install
```

The command downloads and unpacks the packages, initializes the cluster, starts it, generates the passwords and configuration, provisions the roles and databases, and creates the virtual environments. Before it reports ready it checks the catalog against the isolation contract (own CONNECT, no TEMP or schema CREATE for the login, no PUBLIC CONNECT or schema USAGE, least-privilege attributes, default table privileges in `public`, no CONNECT for another runtime login) and connects with each configured runtime credential: each login must authenticate through native libpq passfile selection (0700 parent directory, 0600 file) and reach its own database. Cross-database checks deliberately supply that login's password to verify CONNECT denial rather than a missing password. On a cluster that already has the roles and databases it runs the same checks instead of provisioning again. It exits non-zero, without dropping or changing data, when provisioning is incomplete, a login has no passfile, the cluster does not answer on `PG_PORT`, a passfile is unusable or has incorrect permissions, or a grant differs from the contract.

## Lifecycle

```bash
environments/python-postgresql/setup.sh status
environments/python-postgresql/setup.sh stop
environments/python-postgresql/setup.sh start
```

The cluster does not start at boot or at login. `start` is required after a host restart.

## Connect

Runtime login, with the password taken from the passfile named in the environment file:

```bash
export F51_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/stellatopia-f51"
environments/python-postgresql/setup.sh client lore_library_dev -c "SELECT current_database(), current_user"

set -a; . "$F51_HOME/config/lore_library_dev.env"; set +a
"$F51_HOME/venvs/lore_library/bin/python" -c "import psycopg; print(psycopg.connect().execute('SELECT current_user').fetchone())"
```

Migration/admin authority through the local socket:

```bash
environments/python-postgresql/setup.sh admin lore_library_dev -f migration.sql
```

To remove the environment: `setup.sh stop`, then delete `F51_HOME`.

## Verification

```bash
python3 environments/python-postgresql/verify.py              # without F51-05
python3 environments/python-postgresql/verify.py --lifecycle  # with F51-05
python3 environments/python-postgresql/verify.py --logins     # only runtime credentials and cross-database denial
```

The probe uses synthetic fixtures named with a per-run identifier and removes them on every path, including failed and aborted runs; it removes nothing else. Exit status is 0 when every check passed, 1 when a check failed and 2 when no check failed but a required check was not executed (`NOT TESTED`).

- F51-03 to F51-05 create fixtures in the four delivered databases. The probe therefore runs them only when each database holds nothing but the schema `public`; otherwise the precondition check fails and no fixture is created. Full verification needs an authorized, not yet used environment.
- F51-05 stops and starts the delivered cluster. It runs only with `--lifecycle`, inside an authorized lifecycle window, when no earlier check failed and no other client is connected.

| Scenario | Checks in `verify.py` output |
| --- | --- |
| F51-01 Toolchain | `toolchain_and_isolated_environments`: uv, interpreter, driver and libpq versions; distinct virtual environments per product |
| F51-02 Startup and connection | `service_ready`, `secrets_permission_restricted`, `catalog_grants[...]`, `identity[...]` for each environment |
| F51-03 Read/write | `empty_environment_precondition`, `python_driver_read_write[...]`: parameterized insert, select, update and delete, each committed and observed over a new connection |
| F51-04 Isolation | 12 `cross[...]` connection denials, `bad_credentials[...]`, `forbidden[...]` (CREATE DATABASE, CREATE ROLE, CREATE SCHEMA, CREATE TABLE, CREATE TEMP TABLE, reading an unauthorized schema, connecting to the maintenance database) |
| F51-05 Stop/start | `stop`, `no_connections_accepted_while_stopped`, `start`, `own_database_after_start[...]`, `committed_marker_survives[...]`, 12 `cross_denied_after_start[...]` |
| F51-06 Cleanup and resources | `cleanup`, `no_probe_object_residue`, `delivered_databases_preserved`, `service_available_after_cleanup`; `resources_before`/`resources_after` lines |

A rejected connection is classified by the message the server returns (`database_connect_denied`, `credentials_rejected`, `server_unavailable`), because the driver does not expose the SQLSTATE of a connection-time rejection; statements that fail after connecting are asserted on SQLSTATE `42501`. The `SUMMARY` lines give passed, failed and not-tested counts per scenario.

See [DB-F51](https://github.com/Stellatopia/domain-bricks/issues/38) for the executed results and environment record.
