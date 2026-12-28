# TODO

Only the steps currently in progress live here.

Update after each completed step, purge once done.

Completed work is recorded in the git history and in the action log.

- [ ] CI green on the `zcl_cmd` group support pull request (issue #281).
- [ ] Merge the `zcl_cmd` group support pull request into main.
- [x] Fix `expect_reply: false` ignored on `attr_write` (issue #394): fix boolean inversion in `get_parameters`, pass `expect_reply` through `cluster__write_attributes`.
