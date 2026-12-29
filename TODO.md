# TODO

Only the steps currently in progress live here.

Update after each completed step, purge once done.

Completed work is recorded in the git history and in the action log.

## In progress

- Issue #403 follow-up (reporter feedback on v2.1.6): devices that
  answer both scan passes identically duplicate every attribute
  under `coexists_as_manf`, doubling the scan file. Fix: flag an
  identical same-id manufacturer report as `identical_in_manf`
  (hex code) on the standard entry instead of nesting it; differing
  reports keep `coexists_as_manf`. Identity compares all fields
  including `attribute_value`, except `manf_id`. Also fixes the root
  cause of the PR #406 review finding: `isManf(b"")` treated the
  legacy empty-bytes sentinel as a manufacturer code.
  Branch `fix/scan-identical-in-manf`.
