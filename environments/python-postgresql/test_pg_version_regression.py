#!/usr/bin/env python3
"""DB-F51 PostgreSQL 16 exact archive revision regression test baseline candidate.

Covers the maintenance test criteria documented in
Stellatopia/domain-bricks#38 (comment 7657683039):
- default PG_VERSION pin unchanged (16.15-0ubuntu0.24.04.1) for reproducibility
- explicit F51_PG_VERSION override validation (reject empty, wildcard, non-PG16,
  malformed, or unavailable revisions before download/extract/cluster init)
- never trust a pre-populated/forged cached .deb filename without dpkg-deb
  Package/Version/Architecture and authenticated apt metadata verification
- preexisting installation without override retains status/start compatibility
  without requiring new metadata; explicit differing/unknown F51_PG_VERSION on
  any preexisting binary/cluster refuses before start/provision/write
- opt-in fresh isolated F51_HOME install with explicit available PG16.16
  (F51_TEST_EXPLICIT_PG_VERSION + F51_RUN_FRESH_INSTALL=1): verifies exact
  installed revision metadata, dpkg-deb metadata for postgresql-16,
  postgresql-client-16, libpq5, native server/client version, accepted
  verify.py --logins and lifecycle checks, and bounded cleanup of only the
  task-created disposable directory.

No product behavior in setup.sh is implemented by this candidate baseline.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETUP = HERE / "setup.sh"
VERIFY = HERE / "verify.py"
DEFAULT_PIN = "16.15-0ubuntu0.24.04.1"
EXPLICIT_AVAILABLE = os.environ.get("F51_TEST_EXPLICIT_PG_VERSION", "16.16-0ubuntu0.24.04.1")
TEST_PORT = os.environ.get("F51_TEST_PG_PORT", "15439")


def run_setup(
    *args: str,
    f51_home: Path,
    extra_env: dict[str, str | None] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["F51_HOME"] = str(f51_home)
    env["PG_PORT"] = TEST_PORT
    env.pop("F51_PG_VERSION", None)
    if extra_env:
        for k, v in extra_env.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
    return subprocess.run(
        ["bash", str(SETUP), *args],
        env=env,
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def assert_unprivileged_linux_prerequisites(tc: unittest.TestCase) -> None:
    if os.geteuid() == 0:
        tc.fail("HARNESS (environment, not a behavior result): tests must run as an unprivileged user")
    for cmd in ("apt-get", "apt-cache", "dpkg-deb", "python3", "uv"):
        if shutil.which(cmd) is None:
            tc.fail(f"HARNESS (environment, not a behavior result): missing prerequisite command {cmd!r}")


class TestF51PostgresRevisionRegression(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = Path(tempfile.mkdtemp(prefix="f51-reg-"))
        self.addCleanup(lambda: shutil.rmtree(self.tmpdir, ignore_errors=True))

    def test_default_pin_preserved_in_setup_script(self) -> None:
        """Default pin must stay 16.15-0ubuntu0.24.04.1 for reproducibility."""
        text = SETUP.read_text(encoding="utf-8")
        self.assertIn(DEFAULT_PIN, text, "default PG16 pin must remain 16.15-0ubuntu0.24.04.1")

    def test_malformed_empty_and_wildcard_overrides_refused_before_download_or_init(self) -> None:
        """Malformed/empty/wildcard/non-PG16 F51_PG_VERSION MUST fail closed BEFORE
        any apt download, package extraction, or cluster initialization."""
        assert_unprivileged_linux_prerequisites(self)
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
                home = self.tmpdir / f"bad-{label}"
                proc = run_setup("install", f51_home=home, extra_env={"F51_PG_VERSION": bad_ver})
                self.assertNotEqual(proc.returncode, 0, f"{label}: malformed F51_PG_VERSION unexpectedly succeeded")
                combined = (proc.stdout + "\n" + proc.stderr).lower()
                # Must fail at explicit F51_PG_VERSION validation, NOT by silently ignoring
                # F51_PG_VERSION and falling through to apt-get download of default 16.15!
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
        assert_unprivileged_linux_prerequisites(self)
        missing_ver = "16.99-0ubuntu0.24.04.1"
        home = self.tmpdir / "unavailable"
        proc = run_setup("install", f51_home=home, extra_env={"F51_PG_VERSION": missing_ver})
        self.assertNotEqual(proc.returncode, 0)
        combined = proc.stdout + "\n" + proc.stderr
        self.assertIn(
            missing_ver,
            combined,
            f"setup.sh did not resolve requested F51_PG_VERSION={missing_ver!r} (still used default pin):\n{combined}",
        )
        self.assertFalse((home / "pg" / "app" / "bin" / "postgres").exists())
        self.assertFalse((home / "pg" / "data").exists())

    def test_forged_cached_deb_filename_not_trusted(self) -> None:
        """Pre-populated bogus/mismatched .deb matching expected filename in pg/debs
        MUST NOT bypass apt verification or dpkg-deb Package/Version/Architecture checks."""
        assert_unprivileged_linux_prerequisites(self)
        home = self.tmpdir / "forged-cache"
        debs = home / "pg" / "debs"
        debs.mkdir(parents=True)
        for pkg in ("postgresql-16", "postgresql-client-16", "libpq5"):
            (debs / f"{pkg}_{EXPLICIT_AVAILABLE}_amd64.deb").write_bytes(b"not-a-valid-authenticated-deb")

        proc = run_setup("install", f51_home=home, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE})
        combined = proc.stdout + "\n" + proc.stderr
        # Must NOT fall back to hardcoded 16.15 and must NOT extract forged cached bytes.
        self.assertNotIn(
            DEFAULT_PIN,
            combined,
            f"setup.sh ignored F51_PG_VERSION={EXPLICIT_AVAILABLE!r} and attempted {DEFAULT_PIN}:\n{combined}",
        )
        self.assertNotIn(
            "not a debian format archive",
            combined.lower(),
            f"setup.sh blindly passed unverified cached .deb to dpkg -x instead of verifying/redownloading:\n{combined}",
        )
        self.assertFalse(
            (home / "pg" / "data").exists(),
            "forged cached .deb must never reach cluster init",
        )

    def test_preexisting_install_legacy_status_preserved_and_mismatched_override_refused(self) -> None:
        """Existing install without metadata keeps status working; explicit override on
        preexisting binary/cluster with differing/unknown revision MUST refuse before
        start/provision/write without modifying preexisting state."""
        assert_unprivileged_linux_prerequisites(self)
        home = self.tmpdir / "preexisting"
        bin_dir = home / "pg" / "app" / "bin"
        data_dir = home / "pg" / "data"
        bin_dir.mkdir(parents=True)
        data_dir.mkdir(parents=True)

        # Legacy installation without any new revision metadata file:
        # status must still execute pg_ctl cleanly (returns 3 when stopped).
        pg_ctl_trace = home / "pg_ctl.trace"
        stub_postgres = bin_dir / "postgres"
        stub_postgres.write_text("#!/bin/sh\necho 'postgres (PostgreSQL) 16.15'\n", encoding="utf-8")
        stub_postgres.chmod(0o755)
        stub_pg_ctl = bin_dir / "pg_ctl"
        stub_pg_ctl.write_text(
            f"#!/bin/sh\necho \"$*\" >> {pg_ctl_trace}\nexit 3\n",
            encoding="utf-8",
        )
        stub_pg_ctl.chmod(0o755)
        marker_file = data_dir / "PG_VERSION"
        marker_file.write_text("16\n", encoding="utf-8")

        status_proc = run_setup("status", f51_home=home)
        self.assertEqual(
            status_proc.returncode,
            3,
            f"existing legacy install without metadata broke setup.sh status: rc={status_proc.returncode} out={status_proc.stdout} err={status_proc.stderr}",
        )
        pg_ctl_trace.unlink(missing_ok=True)

        # Explicit F51_PG_VERSION override on preexisting install (unknown/differing revision)
        # MUST fail closed BEFORE pg_ctl/start/provision/write and leave preexisting files untouched.
        override_proc = run_setup("install", f51_home=home, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE})
        self.assertNotEqual(
            override_proc.returncode,
            0,
            f"setup.sh accepted explicit F51_PG_VERSION={EXPLICIT_AVAILABLE!r} on preexisting unknown-revision install instead of refusing",
        )
        self.assertFalse(
            pg_ctl_trace.exists(),
            f"setup.sh reached pg_ctl instead of refusing mismatched F51_PG_VERSION={EXPLICIT_AVAILABLE!r} before start/provision:\n"
            f"STDOUT:\n{override_proc.stdout}\nSTDERR:\n{override_proc.stderr}",
        )
        self.assertEqual(marker_file.read_text(encoding="utf-8"), "16\n")
        self.assertFalse((home / "secrets").exists(), "refused override must not write secrets/config")

    @unittest.skipUnless(
        os.environ.get("F51_RUN_FRESH_INSTALL") == "1",
        "fresh isolated install test gated behind F51_RUN_FRESH_INSTALL=1 (no unintended live install)",
    )
    def test_fresh_explicit_pg16_16_install_metadata_and_logins(self) -> None:
        """Fresh isolated F51_HOME with explicit available PG16.16 override:
        verifies exact package metadata, native server/client version, recorded
        revision metadata, verify.py --logins, lifecycle stop/start, and cleanup."""
        assert_unprivileged_linux_prerequisites(self)
        home = self.tmpdir / "fresh-pg1616"
        try:
            proc = run_setup("install", f51_home=home, extra_env={"F51_PG_VERSION": EXPLICIT_AVAILABLE}, timeout=300)
            self.assertEqual(
                proc.returncode,
                0,
                f"fresh install with F51_PG_VERSION={EXPLICIT_AVAILABLE} failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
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
            ld_path = f"{home}/pg/app/lib:{home}/pg/root/usr/lib/x86_64-linux-gnu"
            env = os.environ.copy()
            env["LD_LIBRARY_PATH"] = ld_path
            for binary in ("postgres", "psql"):
                vproc = subprocess.run(
                    [str(home / "pg" / "app" / "bin" / binary), "--version"],
                    env=env,
                    text=True,
                    capture_output=True,
                    check=True,
                )
                self.assertIn(upstream_ver, vproc.stdout, f"{binary} --version mismatch: {vproc.stdout}")

            # Verify dpkg-deb Package/Version/Architecture for any retained .deb packages.
            for pkg in ("postgresql-16", "postgresql-client-16", "libpq5"):
                deb = home / "pg" / "debs" / f"{pkg}_{EXPLICIT_AVAILABLE}_amd64.deb"
                if deb.is_file():
                    meta = subprocess.check_output(
                        ["dpkg-deb", "-f", str(deb), "Package", "Version", "Architecture"],
                        text=True,
                    )
                    self.assertIn(f"Package: {pkg}", meta)
                    self.assertIn(f"Version: {EXPLICIT_AVAILABLE}", meta)
                    self.assertIn("Architecture: amd64", meta)

            # Reuse accepted verify.py --logins and lifecycle checks.
            venv_env = os.environ.copy()
            venv_env["F51_HOME"] = str(home)
            venv_env["PG_PORT"] = TEST_PORT
            logins = subprocess.run(
                ["python3", str(VERIFY), "--logins"],
                env=venv_env,
                text=True,
                capture_output=True,
                timeout=120,
            )
            self.assertEqual(logins.returncode, 0, f"verify.py --logins failed:\n{logins.stdout}\n{logins.stderr}")

            stop_proc = run_setup("stop", f51_home=home)
            self.assertEqual(stop_proc.returncode, 0, f"stop failed: {stop_proc.stderr}")
            stopped_status = run_setup("status", f51_home=home)
            self.assertEqual(stopped_status.returncode, 3)
            start_proc = run_setup("start", f51_home=home)
            self.assertEqual(start_proc.returncode, 0, f"start failed: {start_proc.stderr}")
            self.assertEqual(run_setup("status", f51_home=home).returncode, 0)
        finally:
            if (home / "pg" / "app" / "bin" / "pg_ctl").exists():
                run_setup("stop", f51_home=home)
            shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
