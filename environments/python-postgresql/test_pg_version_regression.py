#!/usr/bin/env python3
"""DB-F51 PostgreSQL 16 exact archive revision regression test baseline candidate.

Covers the maintenance test criteria documented in
Stellatopia/domain-bricks#38 (comment 7657683039):
- default PG_VERSION pin unchanged (16.15-0ubuntu0.24.04.1) for reproducibility,
  observed from the actual `apt-get download package=version` arguments under an
  extraction barrier, so the observation can never perform an install
- explicit F51_PG_VERSION override validation (reject empty, wildcard, non-PG16,
  malformed, or unavailable revisions before download/extract/cluster init)
- a cached .deb in pg/debs is never trusted: the oracle is explicit rejection
  naming the cached package, before any download or extraction, for garbage
  bytes and for valid .deb files with correct but untrusted metadata
  (F51-CP2-R01)
- preexisting installations: cluster-only, legacy without metadata and
  known-different revision all refuse before start/provision/write with no
  command or state mutation; legacy `status` stays compatible
- opt-in fresh isolated F51_HOME install with explicit available PG16.16
  (F51_RUN_FRESH_INSTALL=1): all three packages are checked with dpkg-deb
  before the first extraction, the bytes handed to every `dpkg -x` are recorded
  at extraction time and must carry the authenticated archive SHA-256 and exact
  metadata, native versions match exactly, the revision is recorded, the
  answering cluster is the owned one, verify.py --logins passes, lifecycle
  checks work, and cleanup happens only after a verified stop (F51-CP2-R01/R02)

Fixture rules: every install fixture registers its cleanup before setup.sh
runs; every setup.sh invocation gets a controlled environment (no inherited
F51_*/PG_* variables), one checked unused port, its own process group and a
PATH command trace. setup.sh calls initdb/pg_ctl/psql by absolute path, so
those are not traced: cluster effects are asserted from filesystem, port and
process observations. No product behavior in setup.sh is implemented by this
candidate baseline.
"""

from __future__ import annotations

import hashlib
import os
import re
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
# Commands setup.sh runs through PATH, recorded as (name, arguments).
TRACED_COMMANDS = ("apt-get", "apt-cache", "dpkg", "dpkg-deb", "sha256sum", "uv")
# Explicit cache-integrity refusal stage: one line per rejected cached archive,
# emitted before any download, extraction or cluster initialization. A bare
# filename inside an unrelated error message does not satisfy it.
CACHE_REJECTION = re.compile(r"^F51 cache integrity rejected: (?P<deb>\S+)$", re.MULTILINE)
# Explicit integrity decision per archive before its extraction: setup.sh states
# that it compared the archive against the authenticated digest and accepted it.
INTEGRITY_ACCEPT = re.compile(r"^F51 package integrity accepted: (?P<deb>\S+)$", re.MULTILINE)
# Traced commands that mutate archives, the unpack tree, venvs or credentials.
MUTATING_COMMANDS = ("apt-get", "dpkg", "uv")

HARNESS = "HARNESS (environment, not a behavior result)"

SHIM = """#!/bin/sh
name="${0##*/}"
printf '%s\\t%s\\n' "$name" "$*" >>"$F51_TEST_COMMAND_TRACE"
if [ "$name" = dpkg-deb ] && [ "$1" = -f ]; then
	# One real invocation: its stdout, joined on one line, and its own exit status.
	out="$(PATH="$F51_TEST_REAL_PATH" dpkg-deb "$@" 2>/dev/null)"; rc=$?
	printf 'VERIFY\\t%s\\t%s\\t%s\\n' "$2" "$rc" "$(printf '%s' "$out" | tr '\\n' ' ')" >>"$F51_TEST_EXTRACT_LEDGER"
fi
if [ "$name" = sha256sum ] && [ "$#" -eq 1 ] && [ -f "$1" ]; then
	printf 'SHA256\\t%s\\t%s\\n' "$1" "$(PATH="$F51_TEST_REAL_PATH" sha256sum "$1" | cut -d' ' -f1)" >>"$F51_TEST_EXTRACT_LEDGER"
fi
if [ "$name" = dpkg ] && [ "$1" = -x ]; then
	printf 'EXTRACT\\t%s\\t%s\\t%s\\n' "$2" "$(sha256sum "$2" | cut -d' ' -f1)" \\
		"$(PATH="$F51_TEST_REAL_PATH" dpkg-deb -f "$2" Package Version Architecture 2>/dev/null | tr '\\n' ' ')" \\
		>>"$F51_TEST_EXTRACT_LEDGER"
fi
case " $F51_TEST_BARRIER " in *" $name "*) exit 99 ;; esac
export PATH="$F51_TEST_REAL_PATH"
exec "$(command -v "$name")" "$@"
"""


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


def owned_processes(home: Path) -> list[int]:
    """PIDs whose command line or environment references the owned directory."""
    needle = str(home).encode()
    mine = os.getpid()
    found: list[int] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == mine:
            continue
        for member in ("cmdline", "environ"):
            try:
                if needle in (entry / member).read_bytes():
                    found.append(int(entry.name))
                    break
            except OSError:
                continue
    return sorted(found)


def snapshot(root: Path) -> dict[str, str]:
    """Content digest of every entry under root, by relative path."""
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


def controlled_environment(home: Path, port: int, harness_home: Path) -> dict[str, str]:
    """Environment every child of the fixture receives: PATH, locale, an owned
    HOME and the variables the scenario sets. Nothing F51_*/PG_* is inherited."""
    harness_home.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", os.defpath),
        "HOME": str(harness_home),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TERM": "dumb",
        "F51_HOME": str(home),
        "PG_PORT": str(port),
    }


class SetupResult:
    """Completed `bash setup.sh` run plus the commands and extractions it made."""

    def __init__(self, proc: subprocess.CompletedProcess[str], trace: list[tuple[str, str]], records: list[tuple[str, ...]]) -> None:
        self.returncode = proc.returncode
        self.stdout = proc.stdout
        self.stderr = proc.stderr
        self.trace = trace
        # Ledger in execution order: ("VERIFY", archive, rc, metadata read),
        # ("SHA256", archive, digest computed) and ("EXTRACT", archive, sha256 at extraction, dpkg-deb metadata at extraction).
        self.records = records
        self.extracts = [(record[1], record[2], record[3]) for record in records if record[0] == "EXTRACT"]

    @property
    def combined(self) -> str:
        return self.stdout + "\n" + self.stderr

    def commands(self, *names: str) -> list[str]:
        return [argv for name, argv in self.trace if name in names]

    def ran(self, *names: str) -> bool:
        return any(name in names for name, _ in self.trace)

    def deb_paths_checked_before_first_extraction(self) -> set[str]:
        """Archive paths given to dpkg-deb before the first `dpkg -x`."""
        seen: set[str] = set()
        for name, argv in self.trace:
            if name == "dpkg" and argv.startswith("-x "):
                break
            if name == "dpkg-deb":
                seen.update(part for part in argv.split(" ")[1:] if part.endswith(".deb"))
        return seen

    def verified_before_first_extraction(self) -> dict[str, tuple[str, str]]:
        """Archives whose dpkg-deb metadata was read successfully and whose
        digest was computed ahead of the first `dpkg -x`, by archive path:
        path -> (metadata, digest). A metadata read that exited non-zero or
        printed nothing is not an observation and is left out."""
        metadata: dict[str, str] = {}
        digests: dict[str, str] = {}
        for record in self.records:
            if record[0] == "EXTRACT":
                break
            if record[0] == "VERIFY" and len(record) == 4:
                status, text = str(record[2]), " ".join(str(record[3]).split())
                if status == "0" and text:
                    metadata[record[1]] = text
            elif record[0] == "SHA256" and len(record) == 3 and str(record[2]):
                digests[record[1]] = str(record[2])
        return {path: (metadata[path], digests[path]) for path in metadata if path in digests}


def run_setup(
    *args: str,
    f51_home: Path,
    trace_dir: Path,
    port: int,
    extra_env: dict[str, str | None] | None = None,
    barrier: tuple[str, ...] = (),
    timeout: int = 120,
) -> SetupResult:
    """Run setup.sh through PATH shims in its own process group.

    Shims record each traced command; `dpkg -x` additionally records the digest
    and metadata of the exact bytes about to be extracted. Commands named in
    `barrier` are recorded and refused instead of run. A timeout kills the whole
    group and is reported as a harness failure.
    """
    shims = trace_dir / "shims"
    shims.mkdir(parents=True, exist_ok=True)
    trace_file = trace_dir / "trace.log"
    ledger = trace_dir / "extract-ledger.log"
    trace_file.write_text("", encoding="utf-8")
    ledger.write_text("", encoding="utf-8")
    for name in TRACED_COMMANDS:
        (shims / name).write_text(SHIM, encoding="utf-8")
        (shims / name).chmod(0o755)
    env = controlled_environment(f51_home, port, trace_dir / "home")
    real_path = env["PATH"]
    env.update(
        {
            "PATH": f"{shims}:{real_path}",
            "F51_TEST_COMMAND_TRACE": str(trace_file),
            "F51_TEST_EXTRACT_LEDGER": str(ledger),
            "F51_TEST_REAL_PATH": real_path,
            "F51_TEST_BARRIER": " ".join(barrier),
        }
    )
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
    records: list[tuple[str, ...]] = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        records.append((parts[0], *[" ".join(part.split()) for part in parts[1:]]))
    return SetupResult(subprocess.CompletedProcess(proc.args, proc.returncode, stdout, stderr), trace, records)


def assert_disposable_environment(tc: unittest.TestCase) -> None:
    if os.environ.get("F51_TEST_DISPOSABLE_ENVIRONMENT") != "1":
        tc.fail(f"{HARNESS}: F51_TEST_DISPOSABLE_ENVIRONMENT=1 is required (disposable authorized environment only)")
    if os.geteuid() == 0:
        tc.fail(f"{HARNESS}: tests must run as an unprivileged user")
    if os.uname().sysname != "Linux" or os.uname().machine != "x86_64":
        tc.fail(f"{HARNESS}: tests must run on Linux x86_64 (got {os.uname().sysname} {os.uname().machine})")
    for cmd in ("apt-get", "apt-cache", "dpkg", "dpkg-deb", "sha256sum", "python3", "uv"):
        if shutil.which(cmd) is None:
            tc.fail(f"{HARNESS}: missing prerequisite command {cmd!r}")


def write_stub_binaries(bin_dir: Path, pg_ctl_exit: int = 3) -> None:
    """Minimal stand-in for an existing installation: postgres and a pg_ctl
    that exits with pg_ctl_exit to every call (3 = stopped, 0 = running)."""
    bin_dir.mkdir(parents=True)
    for name, body in (("postgres", "#!/bin/sh\necho 'postgres (PostgreSQL) 16.15'\n"), ("pg_ctl", f"#!/bin/sh\nexit {pg_ctl_exit}\n")):
        stub = bin_dir / name
        stub.write_text(body, encoding="utf-8")
        stub.chmod(0o755)


def write_valid_untrusted_deb(target: Path, package: str, version: str) -> None:
    """Build a real .deb whose Package/Version/Architecture are correct but whose
    bytes are not the authenticated archive package. Leaves no build residue."""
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


def expected_metadata(package: str, version: str) -> str:
    return f"Package: {package} Version: {version} Architecture: {PACKAGE_ARCH}"


def assert_refused_without_mutation(tc: unittest.TestCase, result: SetupResult, label: str, before: dict[str, str], home: Path) -> None:
    """Refusal contract shared by every negative install: non-zero exit, no
    mutating command, and the observed state byte-identical to `before`."""
    tc.assertNotEqual(result.returncode, 0, f"{label}: setup.sh unexpectedly succeeded\n{result.combined}")
    mutated = result.commands(*MUTATING_COMMANDS)
    tc.assertEqual(mutated, [], f"{label}: refused install executed mutating commands {mutated}")
    tc.assertEqual(snapshot(home), before, f"{label}: refusal changed the state under observation")
    tc.assertFalse((home / "secrets").exists(), f"{label}: refused install wrote secrets/config")


def assert_no_unpack_or_cluster(home: Path, label: str) -> None:
    root = home / "pg" / "root"
    assert not (root.exists() and any(root.rglob("*"))), f"{label}: content was unpacked into pg/root"
    assert not (home / "pg" / "app" / "bin" / "postgres").exists(), f"{label}: binaries were linked into pg/app"
    assert not (home / "pg" / "data").exists(), f"{label}: a cluster directory was created"


class TestF51PostgresRevisionRegression(unittest.TestCase):
    def setUp(self) -> None:
        # unittest runs cleanups last-in-first-out and tearDown before any of
        # them, so the root cleanup is registered first: every fixture's
        # dispose runs ahead of it and no tearDown can remove evidence first.
        self.tmpdir = Path(tempfile.mkdtemp(prefix="f51-reg-"))
        self.retained: set[Path] = set()
        self.disposed: set[Path] = set()
        # Scratch fixtures never run setup.sh; owned fixtures do, and are only
        # ever removed by a positively completed disposal.
        self.scratch: set[Path] = set()
        self.owned: set[Path] = set()
        self.registered: set[Path] = set()
        self.cleanup_order: list[str] = []
        self.addCleanup(self.remove_root)

    def remove_root(self) -> None:
        """Final cleanup: remove the root only once every fixture reached a
        known end state. Retained directories stay in place with the root;
        scratch fixtures that never ran setup.sh are removed; an owned fixture
        that was neither positively disposed nor registered as retained (its
        disposal failed or was interrupted) is kept and reported, never erased;
        any unregistered path is reported and nothing is erased."""
        self.cleanup_order.append("root")
        unknown = sorted(str(path) for path in self.tmpdir.iterdir() if path not in self.registered)
        if unknown:
            self.fail(f"{HARNESS}: unregistered paths left under {self.tmpdir}, nothing removed: {unknown}")
        unfinished = sorted(self.owned - self.retained - self.disposed)
        if unfinished:
            self.retained.update(unfinished)
            print(f"{HARNESS}: owned fixtures without a completed disposal kept under {self.tmpdir}: {sorted(str(path) for path in unfinished)}")
            self.fail(f"{HARNESS}: {len(unfinished) // 2} owned fixture(s) were not positively disposed; directories retained as evidence")
        for path in sorted(self.scratch - self.retained - self.disposed):
            shutil.rmtree(path)
        if self.retained:
            print(f"{HARNESS}: retained evidence kept under {self.tmpdir}: {sorted(str(path) for path in self.retained)}")
            return
        self.tmpdir.rmdir()

    def fixture(self, name: str) -> tuple[Path, Path, int]:
        """Owned F51_HOME, harness directory (trace, shims, HOME) outside it,
        and one checked unused port, created before anything is observed."""
        home = self.tmpdir / name
        trace_dir = self.tmpdir / f"{name}.harness"
        home.mkdir()
        trace_dir.mkdir()
        (trace_dir / "home").mkdir()
        self.registered.update({home, trace_dir})
        self.scratch.update({home, trace_dir})
        return home, trace_dir, reserve_unused_port()

    def own(self, name: str) -> tuple[Path, Path, int]:
        """Fixture whose cleanup is registered before setup.sh can run."""
        home, trace_dir, port = self.fixture(name)
        self.scratch.difference_update({home, trace_dir})
        self.owned.update({home, trace_dir})
        self.addCleanup(self.dispose, home, trace_dir, port)
        return home, trace_dir, port

    def dispose(self, home: Path, trace_dir: Path, port: int) -> None:
        """Stop the owned cluster and prove nothing of it is left before removing
        only the owned directories. The port and process checks run whether or
        not the owned home still exists; stop/status are invoked only when the
        owned binaries are present. Any exception or doubt keeps home and trace
        as evidence and reports the fixture as not disposed."""
        problems: list[str] = []
        if not home.exists():
            problems.append("owned home is missing before disposal")
        try:
            if (home / "pg" / "app" / "bin" / "pg_ctl").exists():
                stop = run_setup("stop", f51_home=home, trace_dir=trace_dir, port=port, timeout=120)
                status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=port)
                if stop.returncode != 0:
                    problems.append(f"stop rc={stop.returncode}")
                if status.returncode != 3:
                    problems.append(f"status rc={status.returncode} after stop")
            if (home / "pg" / "data" / "postmaster.pid").exists():
                problems.append("postmaster.pid still present")
            if port_is_open(port):
                problems.append(f"port {port} still accepts connections")
            live = owned_processes(home)
            if live:
                problems.append(f"live processes reference the directory: {live}")
        except Exception as error:  # retention must also survive harness errors
            problems.append(f"{type(error).__name__}: {error}")
        if problems:
            self.retained.update({home, trace_dir})
            self.fail(f"{HARNESS}: uncertain cleanup for {home}: {'; '.join(problems)}; directories retained as evidence")
        shutil.rmtree(home)
        shutil.rmtree(trace_dir)
        self.disposed.update({home, trace_dir})
        self.cleanup_order.append("dispose")

    # --- default pin -------------------------------------------------------

    def test_default_pin_preserved_in_setup_script(self) -> None:
        """Default pin must stay 16.15-0ubuntu0.24.04.1 for reproducibility."""
        text = SETUP.read_text(encoding="utf-8")
        self.assertIn(DEFAULT_PIN, text, "default PG16 pin must remain 16.15-0ubuntu0.24.04.1")

    def test_default_pin_observed_in_actual_download_arguments(self) -> None:
        """Without F51_PG_VERSION the revision setup.sh actually resolves is read
        from the executed `apt-get download package=version` arguments, not from
        script text. `dpkg` is barred, so the observation can download and
        select but never unpack or install, whatever the archive offers."""
        assert_disposable_environment(self)
        home, trace_dir, port = self.own("default-pin")
        result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, barrier=("dpkg",), timeout=180)
        downloads = [argv.split(" ", 1)[1] for argv in result.commands("apt-get") if argv.startswith("download ")]
        expected_order = [f"{package}={DEFAULT_PIN}" for package in PACKAGES]
        self.assertTrue(downloads, f"setup.sh without override requested no package; trace={result.trace}")
        self.assertEqual(
            downloads,
            expected_order[: len(downloads)],
            f"setup.sh without override requested revisions other than the default pin; trace={result.trace}",
        )
        assert_no_unpack_or_cluster(home, "default pin observation")
        if any(argv.startswith("-x ") for argv in result.commands("dpkg")):
            retained = sorted(p.name for p in (home / "pg" / "debs").iterdir())
            self.assertEqual(retained, sorted(package_deb_name(p, DEFAULT_PIN) for p in PACKAGES), f"selected archives differ from the requested revision: {retained}")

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
                home, trace_dir, port = self.own(f"bad-{label}")
                before = snapshot(home)
                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": bad_ver})
                assert_refused_without_mutation(self, result, f"{label}: malformed F51_PG_VERSION={bad_ver!r}", before, home)
                self.assertNotIn(
                    DEFAULT_PIN,
                    result.combined,
                    f"{label}: setup.sh ignored invalid F51_PG_VERSION={bad_ver!r} and attempted default pin {DEFAULT_PIN}:\n{result.combined}",
                )
                assert_no_unpack_or_cluster(home, label)

    def test_unavailable_exact_revision_fails_before_extract_or_init(self) -> None:
        """Syntactically valid but unavailable PG16 revision must fail before extraction/init."""
        assert_disposable_environment(self)
        missing_ver = "16.99-0ubuntu0.24.04.1"
        home, trace_dir, port = self.own("unavailable")
        result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": missing_ver})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            missing_ver,
            result.combined,
            f"setup.sh did not resolve requested F51_PG_VERSION={missing_ver!r} (still used default pin):\n{result.combined}",
        )
        self.assertNotIn(DEFAULT_PIN, result.combined, f"setup.sh fell back to the default pin:\n{result.combined}")
        self.assertFalse(result.ran("dpkg"), f"unavailable revision reached extraction: {result.trace}")
        assert_no_unpack_or_cluster(home, "unavailable revision")

    # --- cached .deb never trusted (F51-CP2-R01) --------------------------

    def test_forged_cached_deb_filename_not_trusted(self) -> None:
        """A cached .deb under pg/debs is never trusted by filename or by
        dpkg-deb metadata alone: garbage bytes and valid .deb files carrying
        correct Package/Version/Architecture but untrusted digests are both
        rejected as a cache integrity failure that names the cached package,
        before any download, extraction or cluster initialization."""
        assert_disposable_environment(self)
        cases = {
            "garbage-bytes": lambda target, package, version: target.write_bytes(b"not-a-valid-authenticated-deb"),
            "valid-metadata-untrusted-digest": write_valid_untrusted_deb,
        }
        for label, plant in cases.items():
            with self.subTest(case=label):
                home, trace_dir, port = self.own(f"forged-{label}")
                debs = home / "pg" / "debs"
                debs.mkdir(parents=True)
                for package in PACKAGES:
                    plant(debs / package_deb_name(package, EXPLICIT_AVAILABLE), package, EXPLICIT_AVAILABLE)
                before = snapshot(home)

                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE})
                assert_refused_without_mutation(self, result, label, before, home)
                # The refusal must be the explicit cache-integrity stage naming the
                # rejected archive; the archive's filename appearing inside some
                # other error (for example a missing-package message) is not enough.
                planted = {package_deb_name(p, EXPLICIT_AVAILABLE) for p in PACKAGES}
                rejected = {match.group("deb") for match in CACHE_REJECTION.finditer(result.combined)}
                self.assertTrue(
                    rejected,
                    f"{label}: refusal is not an explicit cache integrity rejection naming the cached archive:\n{result.combined}",
                )
                self.assertTrue(
                    rejected <= planted,
                    f"{label}: cache integrity rejection names archives that were not planted: {sorted(rejected - planted)}\n{result.combined}",
                )
                without_stage = CACHE_REJECTION.sub("", result.combined)
                self.assertFalse(
                    any(deb in line for deb in planted for line in without_stage.splitlines() if deb in line and "cache" not in line.lower()),
                    f"{label}: the cached archive is only named by an unrelated error, not rejected as a cache integrity failure:\n{result.combined}",
                )
                self.assertFalse(
                    result.ran("apt-get", "dpkg"),
                    f"{label}: cached archive refusal reached download or extraction: {result.trace}",
                )
                self.assertNotIn(DEFAULT_PIN, result.combined, f"{label}: setup.sh fell back to the default pin instead of the override")
                assert_no_unpack_or_cluster(home, label)

    # --- preexisting installations ----------------------------------------

    def test_preexisting_install_legacy_status_preserved_and_refusals_leave_state_untouched(self) -> None:
        """Legacy `status` keeps working without metadata; cluster-only, legacy
        no-metadata and known-different-revision installs all refuse an install
        with or without an explicit override before any command or state
        mutation, and the preexisting files are byte-identical afterwards."""
        assert_disposable_environment(self)
        home, trace_dir, port = self.own("preexisting")
        data_dir = home / "pg" / "data"
        data_dir.mkdir(parents=True)
        (data_dir / "PG_VERSION").write_text("16\n", encoding="utf-8")

        # Cluster-only (no binaries): nothing may be installed over it.
        for label, override in (("cluster-only", None), ("cluster-only-override", EXPLICIT_AVAILABLE)):
            with self.subTest(case=label):
                before = snapshot(home)
                result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": override})
                assert_refused_without_mutation(self, result, label, before, home)

        # Existing binaries without revision metadata: legacy status must still
        # execute pg_ctl cleanly (returns 3 when stopped).
        write_stub_binaries(home / "pg" / "app" / "bin")
        status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(
            status.returncode,
            3,
            f"existing legacy install without metadata broke setup.sh status: rc={status.returncode} out={status.stdout} err={status.stderr}",
        )

        meta_file = home / "pg" / "PG_PACKAGE_VERSION"
        for label, metadata in (("legacy-no-metadata", None), ("known-different-revision", "16.14-0ubuntu0.24.04.1")):
            if metadata is None:
                meta_file.unlink(missing_ok=True)
            else:
                meta_file.write_text(metadata + "\n", encoding="utf-8")
            for override in (None, EXPLICIT_AVAILABLE):
                with self.subTest(case=label, override=override):
                    before = snapshot(home)
                    result = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": override})
                    assert_refused_without_mutation(self, result, f"{label}", before, home)

    # --- opt-in fresh install ---------------------------------------------

    @unittest.skipUnless(
        os.environ.get("F51_RUN_FRESH_INSTALL") == "1",
        "fresh isolated install test gated behind F51_RUN_FRESH_INSTALL=1 (no unintended live install)",
    )
    def test_fresh_explicit_pg16_16_install_metadata_and_logins(self) -> None:
        """Fresh isolated F51_HOME with explicit available PG16.16 override:
        all three packages are checked with dpkg-deb before the first
        extraction, every `dpkg -x` receives exactly the authenticated archive
        bytes, native versions match exactly, the revision is recorded, the
        answering cluster is the owned one, verify.py --logins passes, lifecycle
        works and the directories are removed only after a verified stop."""
        assert_disposable_environment(self)
        home, trace_dir, port = self.own("fresh-pg1616")
        proc = run_setup("install", f51_home=home, trace_dir=trace_dir, port=port, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE}, timeout=600)
        self.assertEqual(
            proc.returncode,
            0,
            f"fresh install with F51_PG_VERSION={EXPLICIT_AVAILABLE} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )

        # Inventory before extraction and the bytes actually extracted.
        debs = {package: home / "pg" / "debs" / package_deb_name(package, EXPLICIT_AVAILABLE) for package in PACKAGES}
        self.assertTrue(
            {str(p) for p in debs.values()} <= proc.deb_paths_checked_before_first_extraction(),
            f"not all three packages were checked with dpkg-deb before the first extraction; trace={proc.trace}",
        )
        # Metadata verification result and trusted digest comparison for all
        # three archives, recorded before the first extraction, not merely the
        # bytes seen at extraction time.
        verified = proc.verified_before_first_extraction()
        self.assertEqual(
            verified,
            {str(deb): (expected_metadata(package, EXPLICIT_AVAILABLE), TRUSTED_SHA256[package]) for package, deb in debs.items()},
            f"metadata verification and digest comparison of all three archives did not precede the first extraction; ledger={proc.records}",
        )
        # Computing a digest is not comparing it: setup.sh must state, per
        # archive and before extracting it, that it reached an integrity
        # decision against the authenticated digest and accepted the archive.
        accepted = {match.group("deb") for match in INTEGRITY_ACCEPT.finditer(proc.combined)}
        self.assertEqual(
            accepted,
            {deb.name for deb in debs.values()},
            f"setup.sh did not report an accepted integrity decision for each of the three archives:\n{proc.combined}",
        )
        self.assertEqual(
            sorted((Path(path).name, digest, meta) for path, digest, meta in proc.extracts),
            sorted((deb.name, TRUSTED_SHA256[package], expected_metadata(package, EXPLICIT_AVAILABLE)) for package, deb in debs.items()),
            "extractions did not consume exactly the three authenticated packages",
        )
        for package, deb in debs.items():
            self.assertTrue(deb.is_file(), f"verified package not retained: {deb}")
            meta = subprocess.check_output(["dpkg-deb", "-f", str(deb), "Package", "Version", "Architecture"], text=True, env=controlled_environment(home, port, trace_dir / "home"))
            self.assertEqual(" ".join(meta.split()), expected_metadata(package, EXPLICIT_AVAILABLE), f"{package}: dpkg-deb metadata mismatch")
            self.assertEqual(sha256_of(deb), TRUSTED_SHA256[package], f"{package}: retained package is not the authenticated archive package")
            show = subprocess.run(["apt-cache", "show", f"{package}={EXPLICIT_AVAILABLE}"], text=True, capture_output=True, env=controlled_environment(home, port, trace_dir / "home"))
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

        # Native server and client report exactly the requested upstream version.
        upstream_ver = EXPLICIT_AVAILABLE.split("-", 1)[0]
        env = controlled_environment(home, port, trace_dir / "home")
        env["LD_LIBRARY_PATH"] = f"{home}/pg/app/lib:{home}/pg/root/usr/lib/x86_64-linux-gnu"
        for binary in ("postgres", "psql"):
            vproc = subprocess.run([str(home / "pg" / "app" / "bin" / binary), "--version"], env=env, text=True, capture_output=True, check=True)
            self.assertRegex(vproc.stdout.strip(), rf"\(PostgreSQL\) {re.escape(upstream_ver)}$", f"{binary} --version is not exactly {upstream_ver}: {vproc.stdout!r}")

        # The cluster answering on the reserved port is the owned one, and its
        # postmaster is a live process of this directory.
        pid_lines = (home / "pg" / "data" / "postmaster.pid").read_text(encoding="utf-8").splitlines()
        self.assertIn(str(port), pid_lines[:4], f"server on the reserved port is not the owned cluster: {pid_lines[:8]}")
        self.assertIn(str(home / "pg" / "data"), pid_lines[:4], f"server on the reserved port has another data directory: {pid_lines[:8]}")
        self.assertIn(int(pid_lines[0]), owned_processes(home), "postmaster named by postmaster.pid is not a live process of the owned directory")

        # Reuse accepted verify.py --logins and lifecycle checks, same controlled environment.
        venv_env = controlled_environment(home, port, trace_dir / "home")
        logins = subprocess.run(["python3", str(VERIFY), "--logins"], env=venv_env, text=True, capture_output=True, timeout=120)
        self.assertEqual(logins.returncode, 0, f"verify.py --logins failed:\n{logins.stdout}\n{logins.stderr}")

        stop_proc = run_setup("stop", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(stop_proc.returncode, 0, f"stop failed: {stop_proc.stderr}")
        stopped_status = run_setup("status", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(stopped_status.returncode, 3)
        start_proc = run_setup("start", f51_home=home, trace_dir=trace_dir, port=port)
        self.assertEqual(start_proc.returncode, 0, f"start failed: {start_proc.stderr}")
        self.assertEqual(run_setup("status", f51_home=home, trace_dir=trace_dir, port=port).returncode, 0)

    # --- harness controls --------------------------------------------------

    def test_harness_control_snapshot_is_stable_and_clean_fixtures_leave_no_residue(self) -> None:
        """The state oracle does not change when nothing under observation
        changes, does change on any edit, and the counterfeit builder cleans up."""
        home, _, _ = self.fixture("snapshot-control")
        (home / "pg" / "debs").mkdir(parents=True)
        (home / "pg" / "debs" / "a.deb").write_bytes(b"x")
        before = snapshot(home)
        self.assertEqual(snapshot(home), before, "snapshot is not repeatable")
        self.assertFalse(any("harness" in key or key.startswith("home") for key in before), "harness directories leak into the observed state")
        assert_disposable_environment(self)
        write_valid_untrusted_deb(home / "pg" / "debs" / "b.deb", "libpq5", EXPLICIT_AVAILABLE)
        after_build = snapshot(home)
        self.assertEqual(set(after_build) - set(before), {"pg/debs/b.deb"}, f"counterfeit builder left residue: {sorted(after_build)}")
        self.assertTrue((home / "pg" / "debs" / "b.deb").read_bytes().startswith(b"!<arch>"), "counterfeit builder did not produce an ar archive")
        (home / "pg" / "debs" / "a.deb").write_bytes(b"y")
        self.assertNotEqual(snapshot(home), after_build, "snapshot missed a content change")

    def test_harness_control_uncertain_cleanup_retains_evidence(self) -> None:
        """A cluster that still reports running, a leftover pid file or a busy
        port makes cleanup fail as HARNESS and keep the owned directories."""
        assert_disposable_environment(self)
        for label in ("reports-running", "leftover-pid-file", "port-busy"):
            with self.subTest(case=label):
                home, trace_dir, port = self.fixture(f"retention-{label}")
                data_dir = home / "pg" / "data"
                data_dir.mkdir(parents=True)
                listener = None
                if label == "reports-running":
                    write_stub_binaries(home / "pg" / "app" / "bin", pg_ctl_exit=0)
                elif label == "leftover-pid-file":
                    write_stub_binaries(home / "pg" / "app" / "bin")
                    (data_dir / "postmaster.pid").write_text("999999999\n", encoding="utf-8")
                else:
                    write_stub_binaries(home / "pg" / "app" / "bin")
                    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    listener.bind(("127.0.0.1", port))
                    listener.listen(1)
                try:
                    with self.assertRaises(AssertionError) as caught:
                        self.dispose(home, trace_dir, port)
                    self.assertIn("uncertain cleanup", str(caught.exception))
                    self.assertTrue({home, trace_dir} <= self.retained, "uncertain cleanup did not register the directories as retained")
                    self.assertTrue(home.exists() and trace_dir.exists(), "uncertain cleanup removed the directories")
                finally:
                    if listener is not None:
                        listener.close()
                    (data_dir / "postmaster.pid").unlink(missing_ok=True)
                    self.retained.difference_update({home, trace_dir})
        # With the obstacles gone the same fixture is disposed of completely.
        home, trace_dir, port = self.fixture("retention-clean")
        self.dispose(home, trace_dir, port)
        self.assertFalse(home.exists() or trace_dir.exists())

    def lifecycle_body(self) -> None:
        """Body of the nested lifecycle runs below: one owned fixture, then
        the scenario's obstacle. Never collected (no `test` prefix)."""
        home, trace_dir, port = self.own("lifecycle")
        self.lifecycle_fixture = (home, trace_dir, port)
        self.scenario(self, home, trace_dir, port)

    def test_harness_control_unittest_lifecycle_disposes_before_root_and_retains_evidence(self) -> None:
        """The real unittest lifecycle (setUp, body, cleanups last-in-first-out,
        no tearDown) is exercised through TestCase.run. A safe fixture is
        disposed before the root is removed; a missing owned home, a busy port,
        a live owned process and a failing stop invocation each make the run
        report an uncertain cleanup and keep home and trace under the root."""
        assert_disposable_environment(self)

        def safe(case: TestF51PostgresRevisionRegression, home: Path, trace_dir: Path, port: int) -> None:
            return None

        def missing_home(case, home, trace_dir, port) -> None:
            shutil.rmtree(home)

        def busy_port(case, home, trace_dir, port) -> None:
            case.scenario_listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            case.scenario_listener.bind(("127.0.0.1", port))
            case.scenario_listener.listen(1)

        def live_process(case, home, trace_dir, port) -> None:
            # A real, bounded sleeping child that carries the owned path in its
            # environment (so owned_processes can recognise it). GNU sleep
            # rejects extra operands and would exit at once, so the path must
            # not be passed as an argument.
            case.scenario_process = subprocess.Popen(
                ["sleep", "60"],
                env={**os.environ, "F51_TEST_OWNED_HOME": str(home)},
            )
            # Prove the child is alive and recognised before disposal is exercised.
            if case.scenario_process.poll() is not None:
                case.scenario_process = None
                raise AssertionError(f"{HARNESS}: live-process control child exited immediately")
            if case.scenario_process.pid not in owned_processes(home):
                case.scenario_process.kill()
                case.scenario_process.wait()
                case.scenario_process = None
                raise AssertionError(f"{HARNESS}: live-process control child does not reference {home}")

        def stop_exception(case, home, trace_dir, port) -> None:
            # Owned binaries exist, so disposal must invoke stop/status, but
            # the harness directory is read-only: that invocation raises.
            write_stub_binaries(home / "pg" / "app" / "bin")
            trace_dir.chmod(0o500)

        cases = {
            "safe": (safe, False),
            "missing-home": (missing_home, True),
            "busy-port": (busy_port, True),
            "live-process": (live_process, True),
            "stop-exception": (stop_exception, True),
        }
        for label, (scenario, uncertain) in cases.items():
            with self.subTest(case=label):
                case = type(self)("lifecycle_body")
                case.scenario = scenario
                result = unittest.TestResult()
                try:
                    case.run(result)
                finally:
                    listener = getattr(case, "scenario_listener", None)
                    if listener is not None:
                        listener.close()
                    process = getattr(case, "scenario_process", None)
                    if process is not None:
                        process.kill()
                        process.wait()
                home, trace_dir, _ = case.lifecycle_fixture
                reported = [text for _, text in result.errors + result.failures]
                if not uncertain:
                    self.assertTrue(result.wasSuccessful(), f"{label}: safe lifecycle reported problems: {reported}")
                    self.assertEqual(case.cleanup_order, ["dispose", "root"], f"{label}: disposal did not precede root removal")
                    self.assertFalse(case.tmpdir.exists(), f"{label}: disposed fixture root was not removed")
                    continue
                trace_dir.chmod(0o700)
                self.assertFalse(result.wasSuccessful(), f"{label}: uncertain cleanup was not reported")
                self.assertTrue(any("uncertain cleanup" in text for text in reported), f"{label}: reported problems do not name the uncertain cleanup: {reported}")
                self.assertTrue(case.tmpdir.exists() and trace_dir.exists(), f"{label}: trace evidence was removed despite the uncertain cleanup")
                if label != "missing-home":
                    self.assertTrue(home.exists(), f"{label}: owned home was removed despite the uncertain cleanup")
                self.assertEqual(case.cleanup_order, ["root"], f"{label}: fixture recorded as disposed although cleanup was uncertain")
                shutil.rmtree(case.tmpdir)


if __name__ == "__main__":
    unittest.main(verbosity=2)
