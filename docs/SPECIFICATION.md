# zha-toolkit specification

The single source of truth for what zha-toolkit is and must do.

Never build a feature that is not in this document.

When the scope changes, update this document with the code.

The update lands in the same commit, FR number in the message.

## Purpose and context

zha-toolkit is a Home Assistant custom component (domain `zha_toolkit`).

It adds service calls for "rare" Zigbee operations to the ZHA integration.

It is distributed through HACS as a zip release.

The repository also carries blueprints, examples and scripts.

They document the service calls.

## Hard constraints

- Home Assistant custom component; no Home Assistant core change.
- Zigbee hardware is reached only through the ZHA gateway APIs.
- Component dependencies: `zha` (manifest.json).
- Requirements: `aiofiles>=0.4.0`, `pytz>=2016.10`, `zigpy>=2.4.1`.
- The Python version is the one of the running Home Assistant.
- Distribution through HACS with `zip_release: true` (hacs.json).

## Roles

- Home Assistant user: calls the services, uses the config flow UI.
- Maintainer: develops, reviews and releases the component.
- Contributor or agent: follows the project skill and the hooks.

## Functional requirements

### FR-1 Service dispatch framework

The `execute` service dispatches a command to its handler function.

Handlers are named `MODULE_ACTION` in modules of the component.

`register_services` reloads services.yaml and SERVICE_SCHEMAS.

It adds or redefines the services.

Acceptance: a handler is callable through `execute` by name.

It is also callable as its own service once registered.

### FR-2 Bindings and groups

Services:

- `add_group`, `add_to_group`, `remove_group`, `remove_all_groups`.
- `remove_from_group`, `get_groups`, `get_zll_groups`.
- `bind_ieee`, `bind_group`, `binds_get`, `binds_remove_all`.
- `unbind_coordinator`.

Acceptance: each service applies or reports bindings and groups.

Covered by tests/test_binds.py (bind and unbind paths).

### FR-3 Attributes and clusters

Services:

- `attr_read`, `attr_write`, `zcl_cmd`.
- `conf_report`, `conf_report_read`.

Acceptance: attributes are read, written and reporting is configured.

The target is a device or a cluster; `zcl_cmd` also accepts a group.

Covered by tests/test_zcl_attr.py (read, write and report paths).

### FR-4 ZDO and device management

Services:

- `all_routes_and_neighbours`, `get_routes_and_neighbours`.
- `handle_join`, `rejoin`, `leave`, `ieee_ping`.
- `zdo_join_with_code`.

Acceptance: routes, neighbours and joins are retrieved or triggered.

The requests go through ZDO.

### FR-5 Device configuration and repair

Services:

- `reconfigure`, `misc_reinitialize`, `misc_reinterview`.
- `misc_settime`, `scan_device`.

Acceptance: a device is reconfigured, reinitialized or reinterviewed.

Scan results are returned, or the device time is set.

When `scan_device` discovers the same attribute id both with and
without a manufacturer code, the standard entry stays primary and
the manufacturer report is recorded explicitly: flagged
`identical_in_manf` when identical, nested under `coexists_as_manf`
when differing. ZCL 2.6.1.4 allows manufacturer attributes over the
full 16-bit range, so both namespaces can define the same id with
different types; zigpy does not separate the namespaces. Per the
zigpy developer comment in zigpy/zigpy#872
(https://github.com/zigpy/zigpy/issues/872#issuecomment-1000947749,
Adminiuga): "Yes. And whichever manufacturer overrides the standard
attributes to different types would go into my personal blacklist <!-- codespell:ignore -->
;)" — such coexistence is bad practice, but it is recorded
explicitly.

Two reports are *identical* when every field matches except
`manf_id`: `attribute_id`, `attribute_name`, `value_type`, `access`,
`access_acl` and `attribute_value`. An identical report is flagged
on the standard entry with the manufacturer code in hex, and no
entry is duplicated:

```json
"0x0000": {
  "attribute_id": "0x0000",
  "attribute_name": "zcl_version",
  "value_type": ["0x20", "uint8_t", "uint"],
  "access": "READ",
  "access_acl": 1,
  "attribute_value": 3,
  "identical_in_manf": "0x1233"
}
```

A differing report is nested whole under `coexists_as_manf`:

```json
"0x0000": {
  "attribute_id": "0x0000",
  "attribute_name": "zcl_version",
  "value_type": ["0x20", "uint8_t", "uint"],
  "access": "READ",
  "access_acl": 1,
  "attribute_value": 3,
  "coexists_as_manf": {
    "attribute_id": "0x0000",
    "attribute_name": "manf_specific_attr",
    "value_type": ["0x42", "str", "string"],
    "access": "READ|WRITE",
    "access_acl": 3,
    "manf_id": 4659,
    "attribute_value": "abc"
  }
}
```

Limitations of the method: the flags describe the moment of the
reading. The two passes read live values moments apart, so a live
attribute (voltage, power) can show `coexists_as_manf` even when
the device answers both namespaces with the same definition; and a
value that changes between the passes makes otherwise identical
reports differ. The discovery list itself carries no per-attribute
manufacturer marker (records are `attrid`, `datatype`, `acl` only;
the manufacturer code travels in the ZCL frame header), so
namespace membership is inferred from which pass reported the id.
The `identical_in_manf` flag is emitted only for an integer
manufacturer code. The manf pass itself runs only for a manf-like
value (`isManf`): the legacy empty-bytes sentinel `b""` is not
manf-like and skips the pass, and any other non-integer value that
still reaches the merge nests under `coexists_as_manf` instead.

Naming: the flag is named for the namespace where the identical
twin report was received, not for the kept entry —
`identical_in_manf` on a standard entry means the manf namespace
also reported it identically.

Covered by tests/test_reconfigure.py and tests/test_scan_device.py.

### FR-6 Coordinator backup

Services: `backup`, `ezsp_backup`, `znp_backup`.

Acceptance: a coordinator network backup is written to a file.

The backup file is `nwk_backup.json`, git-ignored.

### FR-7 Home Assistant helpers

Services: `ha_set_state`, `zha_devices`.

Acceptance: an entity state is set, or the ZHA device list is returned.

Covered by tests/test_zha_devices_response.py.

### FR-8 Firmware notifications

Service: `ota_notify`.

Acceptance: an OTA update notification is sent to the target device.

### FR-9 Tuya specifics

Service: `tuya_magic`.

Acceptance: the Tuya-specific rejoin sequence runs on the target device.

### FR-10 Config flow

The component offers a config flow to add and configure the integration.

Acceptance: the flow adds the integration entry and stores the defaults.

Covered by tests/test_config_flow.py.

### FR-11 Service call timeout

Service calls accept a timeout parameter.

Acceptance: a service call respects the configured timeout.

Covered by tests/test_service_timeout.py.

### FR-12 Translations

The config flow and services carry UI strings.

Acceptance: the translations files are complete for the shipped languages.

Covered by tests/test_translations.py.

## Data model

- Configuration lives in the Home Assistant config entry.
- The config flow stores the defaults (`default.py`).
- Service parameters are validated through `SERVICE_SCHEMAS`.
- The schemas live in `__init__.py`.
- The component keeps no own database.
- Coordinator backups are written as files (`nwk_backup.json`).

## Non-functional requirements

### NFR-1 Style gate

`pre-commit run --all-files` is green; lines stay within 79 characters.

### NFR-2 Manifest upkeep

A file addition, deletion or move carries its MANIFEST.md row edit.

The edit lands in the same commit.

The harness (tools/zha_toolkit_check/harness.py) fails on manifest drift.

### NFR-3 Structural checks

The harness selftest and the tree run execute in CI (harness.yml).

Locally: `bash scripts/run-tests.sh`.

### NFR-4 Tests

The suite runs on pytest with pytest-homeassistant-custom-component.

New or changed behavior ships with a test that fails without it.

### NFR-5 Security

No secret in the repository or in the logs.

Credentials travel only through CI variables.

The bandit hook gates the code.

Asserts and random use in tests are tolerated (B101, B311).

Zigbee operations stay local (`iot_class: local_polling`).

### NFR-6 Reporting contract

Issues and pull request descriptions follow the reporting contract.

Telegraphic style, reproduction first, pinned permalinks.

The AI analysis workflow (ai-analysis.yml) posts the followup comment.

It updates the comment in place on re-analysis.

It needs the MISTRAL_API_KEY repository secret, set by the owner.

### NFR-7 HACS distribution

A release publishes `zha-toolkit.zip` with the manifest version stamped.

The stamp comes from the tag (release.yml).

## Acceptance criteria summary

- The pipeline is green on every push and pull request.
- It runs pre-commit, harness and validate-hacs.
- Every FR service is callable on a ZHA-enabled Home Assistant.
- Every FR covered by tests/test_*.py stays covered.

## Out of scope

- Support for Zigbee stacks other than the ZHA integration.
- Zigbee2MQTT support.
- A GUI beyond the existing config flow.
- Direct coordinator firmware management.
