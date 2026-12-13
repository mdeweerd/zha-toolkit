"""Structural harness for zha-toolkit.

Checks the committed structure without Home Assistant:

  manifest  MANIFEST.md lists every file of the repository as a
            table (always runs)
  project   component manifest.json, hacs.json and translation
            files are valid JSON, the component domain is
            zha_toolkit, services.yaml exposes service keys, the
            test suite is present

Platform semantics (runtime behavior, service wiring, HACS
compliance) stay with Home Assistant, the HACS action and the test
suite. A tree change without its MANIFEST.md edit fails.

Usage:
  python3 tools/zha_toolkit_check/harness.py [--root DIR] [--selftest]

The file carries no shebang on purpose: files landing through the
repository hosting API get mode 100644 and a shebang would fail the
check-shebang-scripts-are-executable hook. Invoke through python3.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".venv", ".tox", ".mypy_cache"}
MANIFEST_ROW_RE = re.compile(r"^\|\s*`([^`]+)`")
SERVICE_KEY_RE = re.compile(r"^([a-z0-9_]+):\s*$")
DOMAIN = "zha_toolkit"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def walk_files(root: Path) -> list:
    """Every file under root, excluding build and cache directories."""
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and not any(
            part in SKIP_DIRS for part in p.relative_to(root).parts
        ):
            out.append(p)
    return out


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def load_json(path: Path, root: Path, problems: list):
    """Parse a JSON file, record a problem when it is malformed."""
    try:
        return json.loads(read_text(path))
    except ValueError:
        rel = path.relative_to(root).as_posix()
        problems.append(f"project: {rel} is not valid JSON")
        return None


def check_manifest(root: Path) -> tuple:
    """MANIFEST.md lists every file of the tree. Runs in every phase."""
    info: list = []
    problems: list = []
    mf = root / "MANIFEST.md"
    if not mf.is_file():
        info.append("manifest: no MANIFEST.md at the root")
        problems.append("manifest: no MANIFEST.md at the root")
        return info, problems
    listed = []
    for line in read_text(mf).splitlines():
        m = MANIFEST_ROW_RE.match(line.strip())
        if m:
            listed.append(m.group(1))
    actual = [p.relative_to(root).as_posix() for p in walk_files(root)]
    missing = [a for a in actual if a not in listed]
    ghosts = [x for x in listed if x not in actual]
    for a in missing:
        problems.append(f"manifest: {a} not listed in MANIFEST.md")
    for x in ghosts:
        problems.append(f"manifest: ghost entry {x}")
    info.append(f"manifest: {len(actual)} file(s), {len(missing)} unlisted")
    info.append(f"manifest: {len(ghosts)} ghost entry(ies)")
    return info, problems


def check_project(root: Path) -> tuple:
    """Project checks over the committed component files."""
    info: list = []
    problems: list = []
    component = root / "custom_components" / "zha_toolkit"

    manifest_path = component / "manifest.json"
    if not manifest_path.is_file():
        info.append("project: no component manifest.json, checks skipped")
        return info, problems

    manifest = load_json(manifest_path, root, problems)
    if manifest is not None:
        domain = manifest.get("domain")
        if domain != DOMAIN:
            problems.append(f"project: manifest.json domain is {domain!r}")
            problems.append(f"project: expected domain {DOMAIN!r}")
        if not manifest.get("requirements"):
            problems.append("project: manifest.json requirements missing")
        version = manifest.get("version")
        info.append(f"project: domain {domain}, version {version}")

    hacs = root / "hacs.json"
    if hacs.is_file():
        load_json(hacs, root, problems)

    translations = component / "translations"
    if translations.is_dir():
        paths = sorted(translations.glob("*.json"))
        bad = 0
        for path in paths:
            if load_json(path, root, problems) is None:
                bad += 1
        info.append(f"project: {len(paths)} translations, {bad} malformed")

    services = component / "services.yaml"
    if services.is_file():
        keys = []
        for line in read_text(services).splitlines():
            m = SERVICE_KEY_RE.match(line)
            if m:
                keys.append(m.group(1))
        if not keys:
            problems.append("project: no service keys in services.yaml")
        info.append(f"project: {len(keys)} service(s) in services.yaml")

    conftest = root / "tests" / "conftest.py"
    if not conftest.is_file():
        problems.append("project: tests/conftest.py missing")
    else:
        info.append("project: test suite present")

    return info, problems


def run_checks(root: Path) -> tuple:
    info, problems = check_manifest(root)
    i2, p2 = check_project(root)
    return info + i2, problems + p2


def build_fixture(root: Path) -> None:
    """A clean synthetic repository for the selftest."""
    component = root / "custom_components" / "zha_toolkit"
    (component / "translations").mkdir(parents=True)
    (root / "tests").mkdir()
    (component / "__init__.py").write_text("", encoding="utf-8")

    manifest_data = {
        "domain": "zha_toolkit",
        "requirements": ["zigpy"],
        "version": "0.0.0",
    }
    (component / "manifest.json").write_text(
        json.dumps(manifest_data), encoding="utf-8"
    )
    (component / "translations" / "en.json").write_text(
        "{}", encoding="utf-8"
    )
    (component / "services.yaml").write_text(
        "execute:\n  description: run a command\n", encoding="utf-8"
    )
    (root / "hacs.json").write_text(
        json.dumps({"name": "zha-toolkit"}), encoding="utf-8"
    )
    (root / "tests" / "conftest.py").write_text("", encoding="utf-8")

    rows = [
        "| `MANIFEST.md` | manifest. |",
        "| `custom_components/zha_toolkit/__init__.py` | init. |",
        "| `custom_components/zha_toolkit/manifest.json` | manifest. |",
        "| `custom_components/zha_toolkit/services.yaml` | services. |",
        "| `custom_components/zha_toolkit/translations/en.json` | en. |",
        "| `hacs.json` | HACS config. |",
        "| `tests/conftest.py` | test config. |",
    ]
    header = "# MANIFEST\n\n| File | Role |\n| ---- | ---- |\n"
    body = "\n".join(rows) + "\n"
    (root / "MANIFEST.md").write_text(header + body, encoding="utf-8")


def selftest() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        build_fixture(root)
        _, problems = run_checks(root)
        assert not problems, f"clean fixture must pass, got {problems}"

        (root / "src").mkdir()
        (root / "src" / "b.txt").write_text("b", encoding="utf-8")
        _, problems = run_checks(root)
        assert any("b.txt not listed" in p for p in problems), problems

        mf = root / "MANIFEST.md"
        current = mf.read_text(encoding="utf-8")
        ghost = current + "| `gone.txt` | ghost |\n"
        mf.write_text(ghost, encoding="utf-8")
        _, problems = run_checks(root)
        assert any("gone.txt" in p for p in problems), problems

        component = root / "custom_components" / "zha_toolkit"
        (component / "manifest.json").write_text("{", encoding="utf-8")
        _, problems = run_checks(root)
        assert any("not valid JSON" in p for p in problems), problems

        (component / "manifest.json").write_text(
            json.dumps({"domain": "other", "requirements": []}),
            encoding="utf-8",
        )
        _, problems = run_checks(root)
        assert any("expected domain" in p for p in problems), problems

        (component / "services.yaml").write_text(
            "# no service keys here\n", encoding="utf-8"
        )
        _, problems = run_checks(root)
        assert any("services.yaml" in p for p in problems), problems

        (root / "tests" / "conftest.py").unlink()
        _, problems = run_checks(root)
        assert any("conftest.py missing" in p for p in problems), problems

    print("harness.py: selftest OK")


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="Structural checks.")
    ap.add_argument("--root", default=str(repo_root()))
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        selftest()
        return 0
    info, problems = run_checks(Path(args.root).resolve())
    for line in info:
        print(f"harness: {line}")
    for p in problems:
        print(f"harness: ERROR: {p}", file=sys.stderr)
    if problems:
        print(f"harness: {len(problems)} problem(s)", file=sys.stderr)
        return 1
    print("harness: checks OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
