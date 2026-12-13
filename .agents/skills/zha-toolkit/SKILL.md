---
name: zha-toolkit
description: >
  Working conventions for zha-toolkit (Home Assistant custom component
  adding "rare" Zigbee service operations to ZHA). Load before any work
  on this repository: specification location, action log, TODO.md and
  PLAN.md discipline, git through a clone or the repository hosting API,
  issues/work items, and sub-agent usage.
---

# Working conventions for zha-toolkit

Load and follow this file before touching anything in this repository.

## Locations

- Specification (single source of truth): docs/SPECIFICATION.md.
  Never build a feature that is not in it; when the scope changes,
  update it in the same commit as the code, with the FR number in
  the commit message.
- Plan and phasing: PLAN.md, with a short "Done" paragraph appended
  under each item as it is delivered.
- Steps in progress only: TODO.md. Update after each completed step,
  not at the end of the session; purge once done: completed work
  lives in the git history and in the action log. Anything not yet
  actionable goes to the issue tracker, not TODO.
- File manifest: MANIFEST.md at the root, a Markdown table with one
  row per file (backticked path, short description), updated in the
  same commit as any file addition, deletion or move. The .agents files,
  the docs/ files and MANIFEST.md are excluded from mdformat and
  prettier (edit them by hand, never reformat); the harness coverage check enforces the
  manifest.
- Local tooling: tools/zha_toolkit_check/harness.py (structural
  harness, `--selftest` runs its built-in negative cases) and
  scripts/run-tests.sh (staged launcher; `--tests` adds the pytest
  stage; env vars RUNTESTS_TIMEOUT, PYTEST).
- CI: .github/workflows/pre-commit.yml (pre-commit run --all-files),
  harness.yml (harness selftest then tree run), validate-hacs.yml,
  release.yml, release-drafter.yml, stats.yaml, ai-analysis.yml,
  codeql-analysis.yml (dev branch only).
- Release flow: .agents/skills/release-project/SKILL.md.

## Pinned references

- Pre-commit CI runs on Python 3.12.1 (.github/workflows/pre-commit.yml).
- Test suite: pytest with pytest-homeassistant-custom-component
  (>= 0.13.375 pinned in requirements_test.txt, needs Python >= 3.14);
  setup.cfg sets asyncio_mode=strict and the tests/README.md caveats
  apply.
- Component requirements: aiofiles>=0.4.0, pytz>=2016.10,
  zigpy>=2.4.1 (custom_components/zha_toolkit/manifest.json).
- The ai-analysis workflow pins its model id in ai-analysis.yml.

## Commit discipline

- Factual commit messages. Work in a developer clone lands through
  plain git; work from an agent environment lands through the
  repository hosting API or connector as one commit per change set,
  and the pushed content is verified byte for byte after every push
  (blob SHA equal to the locally computed git blob hash).
- Binary or non-ASCII-heavy files go base64-encoded through the same
  route, with a post-push equality check.
- Never leave completed work uncommitted "because it is only
  documentation": specification, plan, TODO and code all land in
  commits.

## Repo hygiene (.gitignore)

- The .gitignore lists the coordinator backup output
  (nwk_backup.json), __pycache__, .mypy_cache and **/*.swp. The
  check: `git status` stays clean after a full local run
  (bash scripts/run-tests.sh --tests); an untracked residue means
  the .gitignore entry is missing.

## Action log

- One entry per session (date, actor, goal, actions, files and objects
  touched, decisions, open questions, next step) on the maintainer's
  private wiki page "Action-Log", outside this repository. Append
  only: never rewrite or delete a past entry. Update the page at the
  end of each session.

## Issues / work items

- Any problem or task not tracked in TODO.md or PLAN.md becomes an
  issue with a short factual title and labels (bug, enhancement,
  triage, security). When picked up, mirror it in TODO.md and
  reference the issue number in commits. A security finding is an
  issue with the security label, never a code comment that silently
  documents a weakness.

## Sub-agents

- Bounded written objectives (files, sections, checks); each
  sub-agent follows these same conventions and the main agent
  consolidates, commits and writes the action log entry; the action
  log states which sub-agent produced what.

## Development constraints (quick reference)

- No Home Assistant core modification; public ZHA/gateway APIs only.
- Handler functions are named MODULE_ACTION in modules under
  custom_components/zha_toolkit/.
- A new service updates params.py, SERVICE_SCHEMAS,
  CMD_TO_INTERNAL_MAP (when the name differs) and services.yaml
  (alphabetical) in the same commit; verify with
  zha_toolkit.register_services.
- Lines stay within 79 characters (black, flake8); pre-commit run
  --all-files is green.
- A file addition, deletion or move carries its MANIFEST.md row edit
  in the same commit (harness-enforced).
- New or changed behavior ships with a test in tests/.
- The .agents, docs/ and MANIFEST.md files are excluded from
  mdformat and prettier: edit them by hand, never reformat them.
- Invoke scripts through bash and the harness through python3:
  files landing through the hosting API carry mode 100644, and a
  shebang would fail the check-shebang-scripts-are-executable hook.

## Definition of done

- Every rule above holds for this change: SPECIFICATION, PLAN and
  TODO exist and are committed; the pipeline is green end to end
  (pre-commit, harness, HACS validation) on every run; the work is
  committed and pushed, TODO purged, the action log entry appended;
  the file manifest matches the tree (the harness coverage check
  passes); and follow-up work is in TODO.md, in PLAN.md, or filed as
  an issue.
- Four verification passes ran with the task, each leaving evidence
  that is a fix or a tracked issue; "it works" alone is never enough:
  - Tests: the new or changed behavior is covered by a test that
    fails without it, and the local launcher plus CI are green.
  - Failure analysis: the ways the change can go wrong are
    enumerated and examined (invalid service parameters, partial
    Zigbee failures, timeouts, reconnects), and each identified
    failure mode is fixed or tracked as an issue.
  - Service smoke: the service calls the change touches are
    exercised on a real Home Assistant instance (config flow pages
    included); a call that answers while logging an error is a
    failure, not a pass.
  - Security audit: what the delivered surface exposes, who may
    reach it, who must not (verified as a failing forbidden case),
    inputs validated, outputs escaped, data isolated.
