# shellcheck shell=bash
# run-tests.sh - local check and test launcher for zha-toolkit.
#
# Mirrors the repository CI on a development host:
#   stage 1  structural harness selftest
#   stage 2  structural harness over the repository tree
#   stage 3  pytest suite (only with --tests)
#
# Usage:
#   bash scripts/run-tests.sh
#   bash scripts/run-tests.sh --tests
#
# Environment variables:
#   RUNTESTS_TIMEOUT  seconds per stage, 0 disables (default 900)
#   PYTEST            pytest command to run (default pytest)
#
# The pytest stage needs a virtualenv with requirements_test.txt
# installed (see tests/README.md for the version constraints).
#
# The file carries no shebang on purpose: files landing through the
# repository hosting API get mode 100644 and a shebang would fail
# the check-shebang-scripts-are-executable hook. Invoke with bash.
# The shell directive on line 1 sets the shell for shellcheck (SC2148).

set -euo pipefail

REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
TIMEOUT="${RUNTESTS_TIMEOUT:-900}"
PYTEST="${PYTEST:-pytest}"
STAGES=2
TESTS=0

log() {
    echo "run-tests: $1"
}

die() {
    echo "run-tests: ERROR: $1" >&2
    exit 1
}

run_with_timeout() {
    if [ "$TIMEOUT" = "0" ]; then
        "$@"
    elif command -v timeout >/dev/null 2>&1; then
        timeout "$TIMEOUT" "$@"
    else
        "$@"
    fi
}

for arg in "$@"; do
    case "$arg" in
        --tests)
            TESTS=1
            STAGES=3
            ;;
        *)
            die "unknown argument: $arg (expected --tests)"
            ;;
    esac
done

cd "$REPO_ROOT" || die "cannot change to the repository root"

command -v python3 >/dev/null 2>&1 || die "python3 not found"
log "python3 $(python3 --version 2>&1)"

HARNESS="tools/zha_toolkit_check/harness.py"

log "stage 1/${STAGES}: harness selftest"
run_with_timeout python3 "$HARNESS" --selftest || die "harness selftest failed"

log "stage 2/${STAGES}: harness over the repository tree"
run_with_timeout python3 "$HARNESS" || die "harness failed"

if [ "$TESTS" = "1" ]; then
    log "stage 3/${STAGES}: pytest test suite"
    command -v "$PYTEST" >/dev/null 2>&1 || die "pytest not found, see tests/README.md"
    run_with_timeout "$PYTEST" tests/ -q || die "pytest failed"
fi

log "all stages passed"
