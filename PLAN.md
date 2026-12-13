# PLAN

Phases group the FRs by value and dependency.

Each phase carries an acceptance line.

When an item is delivered, a short Done paragraph is appended under it.

The plan stays the map, the git history the road.

## Phase 0: Environment and scaffolding

- Specification, plan and TODO (docs/SPECIFICATION.md, PLAN.md,
  TODO.md).
- Project skill (.agents/skills/zha-toolkit/SKILL.md).
- File manifest (MANIFEST.md) with the structural harness
  (tools/zha_toolkit_check/harness.py) and its selftest.
- Local launcher (scripts/run-tests.sh) and the harness CI job
  (.github/workflows/harness.yml).
- MANIFEST.md excluded from mdformat and prettier
  (.pre-commit-config.yaml, .prettierignore).

Acceptance: the pipeline is green end to end.

The harness selftest and tree run are green in CI (NFR-3).

The manifest matches the tree (NFR-2).

The whole delivered set is committed once.

Done: the setup pull request (branch chore/complete-setup).

## Phase 1: Python test job in CI

- A GitHub Actions job installs requirements_test.txt and runs the
  pytest suite, one process per test file.
- The same run is reachable locally through
  `bash scripts/run-tests.sh --tests`.

Deliberately not delivered with phase 0: the environment is heavy.

It pulls the full ZHA stack (requirements_test.txt).

A former lint_python workflow was disabled on this repository.

The job is phased and designed instead of pushed blind.

Acceptance: NFR-4; the pipeline is green with the test job.

Green on every push and pull request.

## Phase 2: Test coverage growth

- Handler-level tests for the binding and group services (FR-2)
  and the attribute services (FR-3).

Acceptance: the delivered FRs keep a test that fails without them.

The suite stays green.

## Later / on demand

- Coordinator-specific handler tests (ezsp, znp).
- Translations beyond the shipped languages (FR-12).
- Coverage reporting.
- mypy strictness increase.
