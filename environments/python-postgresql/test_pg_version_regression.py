#!/usr/bin/env python3
"""DB-F51 PostgreSQL 16 exact archive revision regression test baseline candidate.

Covers the maintenance test criteria documented in
Stellatopia/domain-bricks#38 (comment 7657683039):
- default PG_VERSION pin unchanged (16.15-0ubuntu0.24.04.1) for reproducibility,
  observed from the actual `apt-get download` arguments rather than script text
- explicit F51_PG_VERSION override validation (reject empty, wildcard, non-PG16,
  malformed, or unavailable revisions before download/extract/cluster init)
- a cached .deb in pg/debs is never trusted: the oracle is explicit rejection
  before any extraction (`dpkg` never runs), for garbage bytes and for valid
  .deb files with correct but untrusted metadata (F51-CP2-R01)
- preexisting installations: cluster-only, legacy without metadata and
  known-different revision all refuse before start/provision/write with no
  command mutation; legacy `status` stays compatible
- opt-in fresh isolated F51_HOME install with explicit available PG16.16
  (F51_RUN_FRESH_INSTALL=1): all three packages must be retained with exact
  dpkg-deb metadata and the authenticated archive SHA-256, extraction must
  consume exactly those verified files, native server/client version, recorded
  revision metadata, verify.py --logins, lifecycle checks, and cleanup only
  after a verified stop (F51-CP2-R01/R02)

Every setup.sh invocation runs in a disposable authorized environment with a
controlled environment (no inherited F51_* variables), an unused port, bounded
subprocesses and a PATH command trace. No product behavior in setup.sh is
implemented by this candidate baseline.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETUP = HERE / "setup.sh"
VERIFY = HERE / "verify.py"
DEFAULT_PIN = "16.15-0ubuntu0.24.04.1"
EXPLICIT_AVAILABLE = os.environ.get("F51_TEST_EXPLICIT_PG_VERSION", "16.16-0ubuntu0.24.04.1")
PACKAGE_ARCH = "amd64"
PACKAGES = ("postgresql-16", "postgresql-client-16", "libpq5")
# Authenticated Ubuntu 24.04 noble-updates amd64 archive metadata for
# EXPLICIT_AVAILABLE's default value, recorded in domain-bricks#38 (7679005155
# evidence comment, "Authenticated & Verified SHA256" table).
TRUSTED_SHA256 = {
    "postgresql-16": "bf1f4e1f6b755ce4da092cfb0abe4ff997d3e72083f8232b6eaa1e20b1ad792c",
    "postgresql-client-16": "035f46ef7c74e717ee1136f6483640ddd7295b516086d5c1df9bf5f840044587",
    "libpq5": "d6277585db71a9e280b94129cd391df0f983c2dbc970da7c845e8f81e4cd6fe3",
}
# Commands whose execution by setup.sh is recorded (name, arguments).
TRACED_COMMANDS = ("apt-get", "apt-cache", "dpkg", "dpkg-deb", "initdb", "pg_ctl", "pg_isready", "psql", "uv")
# Commands that mutate archives, clusters, credentials or the environment.
MUTATING_COMMANDS = ("apt-get", "dpkg", "initdb", "pg_ctl", "psql", "uv")

HARNESS = "HARNESS (environment, not a behavior result)"


def package_deb_name(package: str, version: str) -> str:
    return f"{package}_{version}_{PACKAGE_ARCH}.deb"


def reserve_unused_port() -> int:
    """Bind an ephemeral loopback port so the fixture never reuses a busy one."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def port_is_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def snapshot(root: Path) -> dict[str, str]:
    """Content digest of every regular file under root, by relative path."""
    state: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            state[rel] = f"link:{os.readlink(path)}"
        elif path.is_dir():
            state[rel] = "dir"
        elif path.is_file():
            state[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            state[rel] = "other"
    return state


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def install_command_trace(trace_dir: Path) -> None:
    """Create one logging shim per traced command; each records itself and then
    executes the real command found on the original PATH."""
    trace_dir.mkdir(parents=True, exist_ok=True)
    real_path = os.environ.get("PATH", os.defpath)
    shim = (
        "#!/bin/sh\n"
        'name="${0##*/}"\n'
        'printf \'%s\\t%s\\n\' "$name" "$*" >>"$F51_TEST_COMMAND_TRACE"\n'
        'export PATH="$F51_TEST_REAL_PATH"\n'
        'exec "$(command -v "$name")" "$@"\n'
    )
    for name in TRACED_COMMANDS:
        (trace_dir / name).write_text(shim, encoding="utf-8")
        (trace_dir / name).chmod(0o755)
    return real_path


class SetupResult:
    """Completed `bash setup.sh` run plus the commands it executed."""

    def __init__(self, proc: subprocess.CompletedProcess[str], trace: list[tuple[str, str]]) -> None:
        self.returncode = proc.returncode
        self.stdout = proc.stdout
        self.stderr = proc.stderr
        self.trace = trace

    @property
    def combined(self) -> str:
        return self.stdout + "\n" + self.stderr

    def commands(self, *names: str) -> list[str]:
        return [argv for name, argv in self.trace if name in names]

    def ran(self, *names: str) -> bool:
        return any(name in names for name, _ in self.trace)


def run_setup(
    *args: str,
    f51_home: Path,
    trace_dir: Path,
    port: int,
    extra_env: dict[str, str | None] | None = None,
    timeout: int = 120,
) -> SetupResult:
    """Run setup.sh with a controlled environment in its own process group.

    Only PATH, locale, the owned HOME and the variables the fixture sets reach
    the script; nothing F51_*/PG_* is inherited from the test runner. A
    timeout kills the whole group and is reported as a harness failure.
    """
    (f51_home / "home").mkdir(parents=True, exist_ok=True)
    real_path = install_command_trace(trace_dir)
    trace_file = trace_dir / "trace.log"
    trace_file.write_text("", encoding="utf-8")
    env = {
        "PATH": f"{trace_dir}:{real_path}",
        "F51_TEST_COMMAND_TRACE": str(trace_file),
        "F51_TEST_REAL_PATH": real_path,
        "HOME": str(f51_home / "home"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "dumb",
        "F51_HOME": str(f51_home),
        "PG_PORT": str(port),
    }
    for key, value in (extra_env or {}).items():
        if value is not None:
            env[key] = value
    proc = subprocess.Popen(
        ["bash", str(SETUP), *args],
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise AssertionError(f"{HARNESS}: setup.sh {args[0]} did not finish within {timeout}s") from None
    trace: list[tuple[str, str]] = []
    for line in trace_file.read_text(encoding="utf-8").splitlines():
        name, _, argv = line.partition("\t")
        trace.append((name, argv))
    return SetupResult(subprocess.CompletedProcess(proc.args, proc.returncode, stdout, stderr), trace)


def assert_disposable_environment(tc: unittest.TestCase) -> None:
    if os.environ.get("F51_TEST_DISPOSABLE_ENVIRONMENT") != "1":
        tc.fail(f"{HARNESS}: F51_TEST_DISPOSABLE_ENVIRONMENT=1 is required (disposable authorized environment only)")
    if os.geteuid() == 0:
        tc.fail(f"{HARNESS}: tests must run as an unprivileged user")
    if os.uname().sysname != "Linux" or os.uname().machine != "x86_64":
        tc.fail(f"{HARNESS}: tests must run on Linux x86_64 (got {os.uname().sysname} {os.uname().machine})")
    for cmd in ("apt-get", "apt-cache", "dpkg", "dpkg-deb", "python3", "uv"):
        if shutil.which(cmd) is None:
            tc.fail(f"{HARNESS}: missing prerequisite command {cmd!r}")


def write_stub_binaries(bin_dir: Path) -> None:
    """Minimal stand-in for an existing installation: postgres and a pg_ctl that
    reports "stopped" (exit 3) to every call."""
    bin_dir.mkdir(parents=True)
    for name, body in (("postgres", "#!/bin/sh\necho 'postgres (PostgreSQL) 16.15'\n"), ("pg_ctl", "#!/bin/sh\nexit 3\n")):
        stub = bin_dir / name
        stub.write_text(body, encoding="utf-8")
        stub.chmod(0o755)


def write_valid_untrusted_deb(target: Path, package: str, version: str) -> None:
    """Build a real .deb whose Package/Version/Architecture are correct but whose
    bytes are not the authenticated archive package."""
    root = target.parent / f"build-{package}"
    (root / "DEBIAN").mkdir(parents=True)
    (root / "DEBIAN" / "control").write_text(
        f"Package: {package}\nVersion: {version}\nArchitecture: {PACKAGE_ARCH}\n"
        "Maintainer: fixture <fixture@example.invalid>\nSection: misc\nPriority: optional\n",
        encoding="utf-8",
    )
    (root / "usr" / "share" / package).mkdir(parents=True)
    (root / "usr" / "share" / package / "fixture").write_text("untrusted fixture content\n", encoding="utf-8")
    subprocess.run(["dpkg-deb", "--build", "--root-owner-group", str(root), str(target)], check=True, capture_output=True)
    shutil.rmtree(root)


def assert_refused_without_mutation(tc: unittest.TestCase, result: SetupResult, label: str, *detail: str) -> None:
    tc.assertNotEqual(result.returncode, 0, f"{label}: setup.sh unexpectedly succeeded\n{result.combined}")
    mutated = result.commands(*MUTATING_COMMANDS)
    tc.assertEqual(
        mutated,
        [],
        f"{label}: refused install executed mutating commands {mutated}",
    )
    for text in detail:
        tc.assertIn(text, result.combined, f"{label}: refusal output does not name {text!r}:\n{result.combined}")


class TestF51PostgresRevisionRegression(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = Path(tempfile.mkdtemp(prefix="f51-reg-"))
        self.retained: set[Path] = set()

    def tearDown(self) -> None:
        # Remove only directories this run owned and disposed; uncertain stops
        # keep their whole directory as evidence.
        for child in self.tmpdir.iterdir():
            if child not in self.retained:
                shutil.rmtree(child, ignore_errors=True)
        if not self.retained:
            self.tmpdir.rmdir()

    def fixture(self, name: str) -> tuple[Path, Path]:
        home = self.tmpdir / name
        trace_dir = self.tmpdir / f"{name}.trace"
        home.mkdir()
        return home, trace_dir

    def dispose(self, home: Path, trace_dir: Path, port: int) -> None:
        """Stop the owned cluster, prove it is gone, then remove only the owned directory."""
        if not home.exists():
            return
        if (home / "pg" / "app" / "bin" / "pg_ctl").exists():
            run_setup("stop", f51_home=home, trace_dir=trace_dir, port=port, timeout=120)
            status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=port)
            stopped = status.returncode == 3
        else:
            status = None
            stopped = True
        pid_file = home / "pg" / "data" / "postmaster.pid"
        certain = stopped and not pid_file.exists() and not port_is_open(port)
        if not certain:
            self.retained.add(home)
            self.fail(
                f"{HARNESS}: uncertain stop for {home} (status rc={status and status.returncode}, "
                f"pid_file={pid_file.exists()}, port_open={port_is_open(port)}); directory retained as evidence"
            )
        shutil.rmtree(home)

    # --- default pin -------------------------------------------------------

    def test_default_pin_preserved_in_setup_script(self) -> None:
        """Default pin must stay 16.15-0ubuntu0.24.04.1 for reproducibility."""
        text = SETUP.read_text(encoding="utf-8")
        self.assertIn(DEFAULT_PIN, text, "default PG16 pin must remain 16.15-0ubuntu0.24.04.1")

    def test_default_pin_observed_in_actual_download_arguments(self) -> None:
        """Without F51_PG_VERSION the revision setup.sh actually resolves is read
        from the executed `apt-get download package=version` arguments, not from
        script text. Whatever the archive answers, no other revision is requested."""
        assert_disposable_environment(self)
        home, trace_dir = self.fixture("default-pin")
        self.addCleanup(self.dispose, home, trace_dir, 0)
        port = reserve_unused_port()
        self.addCleanup(self.dispose, home, trace_dir, port)
        result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port)
        downloads = [argv for argv in result.commands("apt-get") if argv.startswith("download")]
        requested = {argv.split(" ", 1)[1] for argv in downloads}
        # An archive answer that fails stops the install early, so the oracle is
        # "nothing but the default pin is ever requested", in package order.
        expected_order = [f"{package}={DEFAULT_PIN}" for package in PACKAGES]
        self.assertTrue(requested, f"setup.sh without override requested no package; trace={result.trace}")
        self.assertTrue(
            requested <= set(expected_order) and [a.split(" ", 1)[1] for a in downloads] == expected_order[: len(downloads)],
            f"setup.sh without override requested revisions other than the default pin; trace={result.trace}",
        )
        self.assertNotIn("F51_PG_VERSION", " ".join(result.commands()), "no override is set in this scenario")
        if result.returncode == 0:
            # The archive still offers the default pin: the installed revision must be it.
            recorded = [p.read_text(encoding="utf-8").strip() for p in (home / "pg").glob("*version*") if p.is_file()]
            self.assertTrue(any(DEFAULT_PIN in t for t in recorded), f"default pin installed but not recorded: {recorded}")
            extracted = sorted(Path(a.split(" ")[1]).name for a in result.commands("dpkg") if a.startswith("-x "))
            self.assertEqual(extracted, sorted(package_deb_name(p, DEFAULT_PIN) for p in PACKAGES), f"unexpected archives extracted: {extracted}")
        else:
            self.assertIn(DEFAULT_PIN, result.combined)
            self.assertFalse(result.ran("dpkg", "initdb", "pg_ctl"), f"failed default install reached extraction/cluster commands: {result.trace}")
            self.assertFalse((home / "pg" / "data").exists())

    # --- explicit override validation -------------------------------------

    def test_malformed_empty_and_wildcard_overrides_refused_before_download_or_init(self) -> None:
        """Malformed/empty/wildcard/non-PG16 F51_PG_VERSION MUST fail closed BEFORE
        any apt download, package extraction, or cluster initialization."""
        assert_disposable_environment(self)
        invalid_cases = [
            ("empty", ""),
            ("wildcard-star", "16.*"),
            ("wildcard-question", "16.1?-0ubuntu0.24.04.1"),
            ("wrong-major", "17.0-0ubuntu0.24.04.1"),
            ("shell-injection", "16.16-0ubuntu0.24.04.1;id"),
            ("path-traversal", "../16.16-0ubuntu0.24.04.1"),
            ("whitespace", "16.16-0ubuntu0.24.04.1 "),
        ]
        for label, bad_ver in invalid_cases:
            with self.subTest(case=label, version=bad_ver):
                home, trace_dir = self.fixture(f"bad-{label}")
                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port(), extra_env={"F51_PG_VERSION": bad_ver})
                combined = result.combined.lower()
                self.assertNotEqual(result.returncode, 0, f"{label}: malformed F51_PG_VERSION unexpectedly succeeded")
                self.assertNotIn(
                    DEFAULT_PIN,
                    combined,
                    f"{label}: setup.sh ignored invalid F51_PG_VERSION={bad_ver!r} and attempted default pin {DEFAULT_PIN}:\n{combined}",
                )
                self.assertFalse(
                    (home / "pg" / "debs").exists(),
                    f"{label}: pg/debs created despite invalid F51_PG_VERSION={bad_ver!r}",
                )
                self.assertFalse(
                    (home / "pg" / "data").exists(),
                    f"{label}: pg/data created despite invalid F51_PG_VERSION={bad_ver!r}",
                )

    def test_unavailable_exact_revision_fails_before_extract_or_init(self) -> None:
        """Syntactically valid but unavailable PG16 revision must fail before extraction/init."""
        assert_disposable_environment(self)
        missing_ver = "16.99-0ubuntu0.24.04.1"
        home, trace_dir = self.fixture("unavailable")
        result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port(), extra_env={"F51_PG_VERSION": missing_ver})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            missing_ver,
            result.combined,
            f"setup.sh did not resolve requested F51_PG_VERSION={missing_ver!r} (still used default pin):\n{result.combined}",
        )
        self.assertNotIn(DEFAULT_PIN, result.combined, f"setup.sh fell back to the default pin:\n{result.combined}")
        self.assertFalse(result.ran("dpkg", "initdb", "pg_ctl"), f"unavailable revision reached extraction/cluster commands: {result.trace}")
        self.assertFalse((home / "pg" / "app" / "bin" / "postgres").exists())
        self.assertFalse((home / "pg" / "data").exists())

    # --- cached .deb never trusted (F51-CP2-R01) --------------------------

    def test_forged_cached_deb_filename_not_trusted(self) -> None:
        """A cached .deb under pg/debs is never trusted by filename or by
        dpkg-deb metadata alone: garbage bytes and valid .deb files carrying
        correct Package/Version/Architecture but untrusted digests are both
        rejected before any extraction, cluster init or network use."""
        assert_disposable_environment(self)
        cases = {
            "garbage-bytes": lambda target, package, version: target.write_bytes(b"not-a-valid-authenticated-deb"),
            "valid-metadata-untrusted-digest": write_valid_untrusted_deb,
        }
        for label, plant in cases.items():
            with self.subTest(case=label):
                home, trace_dir = self.fixture(f"forged-{label}")
                debs = home / "pg" / "debs"
                debs.mkdir(parents=True)
                for package in PACKAGES:
                    plant(debs / package_deb_name(package, EXPLICIT_AVAILABLE), package, EXPLICIT_AVAILABLE)
                before = snapshot(home)

                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port(), extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE})
                assert_refused_without_mutation(self, result, label, EXPLICIT_AVAILABLE)
                self.assertNotIn(DEFAULT_PIN, result.combined, f"setup.sh fell back to the default pin instead of the override")
                self.assertFalse(result.ran("apt-get"), f"cached untrusted package triggered a download instead of explicit rejection: {result.trace}")
                self.assertFalse((home / "pg" / "root").exists() and any((home / "pg" / "root").rglob("*")), f"untrusted cached .deb was extracted into pg/root")
                self.assertFalse((home / "pg" / "data").exists(), "untrusted cached .deb must never reach cluster init")
                self.assertEqual(snapshot(home), before, f"refusal modified the fixture-planted cache")

    # --- preexisting installations ----------------------------------------

    def test_preexisting_install_legacy_status_preserved_and_refusals_leave_state_untouched(self) -> None:
        """Legacy `status` keeps working without metadata; cluster-only, legacy
        no-metadata and known-different-revision installs all refuse an install
        with or without an explicit override before any command mutation, and
        the preexisting files are byte-identical afterwards."""
        home, trace_dir = self.fixture("preexisting")
        data_dir = home / "pg" / "data"
        data_dir.mkdir(parents=True)
        (data_dir / "PG_VERSION").write_text("16\n", encoding="utf-8")

        # Cluster-only (no binaries): nothing may be installed over it.
        assert_disposable_environment(self)
        for label, override in (("cluster-only", None), ("cluster-only-override", EXPLICIT_AVAILABLE)):
            with self.subTest(case=label):
                before = snapshot(home)
                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port(), extra_env={"F51_PG_VERSION": override})
                assert_refused_without_mutation(self, result, label)
                self.assertEqual(snapshot(home), before, f"{label}: refusal modified preexisting state")
                self.assertFalse((home / "secrets").exists(), f"{label}: refused install wrote secrets/config")

        # Existing binaries without revision metadata: legacy status must still
        # execute pg_ctl cleanly (returns 3 when stopped).
        write_stub_binaries(home / "pg" / "app" / "bin")
        status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port())
        self.assertEqual(
            status.returncode,
            3,
            f"existing legacy install without metadata broke setup.sh status: rc={status.returncode} out={status.stdout} err={status.stderr}",
        )

        for label, metadata in (("legacy-no-metadata", None), ("known-different-revision", "16.14-0ubuntu0.24.04.1")):
            with self.subTest(case=label):
                meta_file = home / "pg" / "PG_PACKAGE_VERSION"
                if metadata is None:
                    meta_file.unlink(missing_ok=True)
                else:
                    meta_file.write_text(metadata + "\n", encoding="utf-8")
                before = snapshot(home)
                for override in (None, EXPLICIT_AVAILABLE):
                    with self.subTest(override=override):
                        result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=reserve_unused_port(), extra_env={"F51_PG_VERSION": override})
                        assert_refused_without_mutation(self, result, f"{label}/{override}")
                        self.assertEqual(snapshot(home), before, f"{label}: refusal modified preexisting state")
                        self.assertFalse((home / "secrets").exists(), f"{label}: refused install wrote secrets/config")

    # --- opt-in fresh install ---------------------------------------------

    @unittest.skipUnless(
        os.environ.get("F51_RUN_FRESH_INSTALL") == "1",
        "fresh isolated install test gated behind F51_RUN_FRESH_INSTALL=1 (no unintended live install)",
    )
    def test_fresh_explicit_pg16_16_install_metadata_and_logins(self) -> None:
        """Fresh isolated F51_HOME with explicit available PG16.16 override:
        all three packages are retained with exact metadata and authenticated
        digests, exactly those files are extracted, native versions match, the
        revision is recorded, verify.py --logins passes, lifecycle works and the
        directory is removed only after a verified stop."""
        assert_disposable_environment(self)
        port = reserve_unused_port()
        home, trace_dir = self.fixture("fresh-pg1616")
        self.addCleanup(self.dispose, home, trace_dir, port)
        proc = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE}, timeout=600)
        self.assertEqual(
            proc.returncode,
            0,
            f"fresh install with F51_PG_VERSION={EXPLICIT_AVAILABLE} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )

        # Exact retained packages: all three must be present with exact
        # dpkg-deb Package/Version/Architecture and the authenticated digest.
        extracted = sorted(Path(argv.split(" ")[1]).name for argv in proc.commands("dpkg") if argv.startswith("-x "))
        self.assertEqual(extracted, sorted(package_deb_name(p, EXPLICIT_AVAILABLE) for p in PACKAGES), f"extraction did not consume exactly the three requested packages: {extracted}")
        for package in PACKAGES:
            deb = home / "pg" / "debs" / package_deb_name(package, EXPLICIT_AVAILABLE)
            self.assertTrue(deb.is_file(), f"verified package not retained: {deb}")
            meta = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Package", "Version", "Architecture"], text=True)
            self.assertEqual(
                meta.split(),
                ["Package:", package, "Version:", EXPLICIT_AVAILABLE, "Architecture:", PACKAGE_ARCH],
                f"{package}: dpkg-deb metadata mismatch",
            )
            self.assertEqual(sha256_of(deb), TRUSTED_SHA256[package], f"{package}: retained package is not the authenticated archive package")
            show = subprocess.run(["apt-cache", "show", f"{package}={EXPLICIT_AVAILABLE}"], text=True, capture_output=True)
            listed = [line.split(":", 1)[1].strip() for line in show.stdout.splitlines() if line.startswith("SHA256:")]
            if not listed:
                self.fail(f"{HARNESS}: the authenticated archive no longer offers {package}={EXPLICIT_AVAILABLE}; update EXPLICIT_AVAILABLE and TRUSTED_SHA256 from authenticated metadata")
            self.assertIn(TRUSTED_SHA256[package], listed, f"{package}: recorded trusted digest disagrees with the authenticated archive metadata")

        # Recorded installed revision metadata must exist under F51_HOME and contain exact revision.
        meta_candidates = [
            home / "pg" / "PG_PACKAGE_VERSION",
            home / "pg" / "version",
            home / "pg" / "installed-version",
            home / "pg" / "package-version",
        ]
        meta_texts = [p.read_text(encoding="utf-8").strip() for p in meta_candidates if p.is_file()]
        self.assertTrue(
            any(EXPLICIT_AVAILABLE in t for t in meta_texts),
            f"expected recorded installed revision {EXPLICIT_AVAILABLE!r} under {home / 'pg'}",
        )

        # Verify native server and client binary versions match requested upstream version (e.g. 16.16).
        upstream_ver = EXPLICIT_AVAILABLE.split("-", 1)[0]
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = f"{home}/pg/app/lib:{home}/pg/root/usr/lib/x86_64-linux-gnu"
        for binary in ("postgres", "psql"):
            vproc = subprocess.run(
                [str(home / "pg" / "app" / "bin" / binary), "--version"],
                env=env,
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertIn(upstream_ver, vproc.stdout, f"{binary} --version mismatch: {vproc.stdout}")

        # The cluster answering on the reserved port must be the owned one.
        pid_lines = (home / "pg" / "data" / "postmaster.pid").read_text(encoding="utf-8").splitlines()
        self.assertIn(str(port), pid_lines, f"server on the reserved port is not the owned cluster: {pid_lines[:8]}")
        self.assertIn(str(home / "pg" / "data"), pid_lines, f"server on the reserved port has another data directory: {pid_lines[:8]}")

        # Reuse accepted verify.py --logins and lifecycle checks.
        venv_env = os.environ.copy()
        venv_env["F51_HOME"] = str(home)
        venv_env["PG_PORT"] = str(port)
        logins = subprocess.run(
            ["python3", str(VERIFY), "--logins"],
            env=venv_env,
            text=True,
            capture_output=True,
            timeout=120,
        )
        self.assertEqual(logins.returncode, 0, f"verify.py --logins failed:\n{logins.stdout}\n{logins.stderr}")

        stop_proc = run_setup("stop", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(stop_proc.returncode, 0, f"stop failed: {stop_proc.stderr}")
        stopped_status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(stopped_status.returncode, 3)
        start_proc = run_setup("start", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(start_proc.returncode, 0, f"start failed: {start_proc.stderr}")
        self.assertEqual(run_setup("status", f51_home=home, trace_dir=trace_dir, port=port).returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
