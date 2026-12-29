# TODO

Only the steps currently in progress live here.

Update after each completed step, purge once done.

Completed work is recorded in the git history and in the action log.

## In progress

- Issue #403: `scan_device` loses `attribute_value` for standard
  attributes when the endpoint has a manufacturer id. `read_attr` calls
  `cluster.read_attributes()`, whose `find_attribute` lookup raises
  KeyError for the whole chunk when one id has no definition for the
  manufacturer code; the manufacturer pass in `scan_cluster` then
  overwrites valued entries with valueless ones. Fix: read raw
  attribute ids (as `utils.cluster_read_attributes` does for
  attr_read/attr_write) and keep the entry that has a value on merge.
  Branch `fix/scan-device-manf-403`.
