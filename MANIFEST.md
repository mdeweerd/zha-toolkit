# MANIFEST

One row per file, updated in the same commit as any file addition,
deletion or move (enforced by tools/zha_toolkit_check/harness.py).
Excluded from mdformat and prettier: the rows stay byte-stable.

| File | Role |
| ---- | ---- |
| `.agents/skills/release-project/SKILL.md` | release process skill. |
| `.agents/skills/zha-toolkit/SKILL.md` | working conventions skill. |
| `.github/CODEOWNERS` | default code owner. |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | bug report form. |
| `.github/ISSUE_TEMPLATE/config.yml` | issue template chooser config. |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | feature request form. |
| `.github/dependabot.yml` | dependency update configuration. |
| `.github/pull_request_template.md` | pull request reporting contract. |
| `.github/release-drafter.yml` | release drafter categories and labels. |
| `.github/scripts/gen_stats.sh` | regenerate the STATS.md badges. |
| `.github/scripts/update_hacs_manifest.py` | stamp the manifest version in releases. |
| `.github/workflows/ai-analysis.yml` | AI analysis of issues and pull requests. |
| `.github/workflows/codeql-analysis.yml` | CodeQL security analysis. |
| `.github/workflows/harness.yml` | structural harness CI job. |
| `.github/workflows/lint_python.yml.disabled` | disabled legacy lint workflow. |
| `.github/workflows/pre-commit.yml` | pre-commit CI job. |
| `.github/workflows/release-drafter.yml` | release draft notes workflow. |
| `.github/workflows/release.yml` | release zip build and upload. |
| `.github/workflows/stats.yaml` | download statistics workflow. |
| `.github/workflows/validate-hacs.yml` | HACS and hassfest validation. |
| `.gitignore` | git ignore rules. |
| `.pre-commit-config.yaml` | pre-commit hook definitions. |
| `.prettierignore` | files excluded from prettier. |
| `.prettierrc.yml` | prettier options. |
| `Contributing.md` | contribution guide. |
| `LICENSE` | project license. |
| `MANIFEST.md` | this file manifest. |
| `PLAN.md` | project phases and delivery state. |
| `README.md` | user and service documentation. |
| `STATS.md` | release download statistics (generated). |
| `TODO.md` | steps currently in progress. |
| `blueprints/README.md` | blueprint index. |
| `blueprints/backup.yaml` | daily coordinator backup blueprint. |
| `blueprints/backup_znp.yaml` | daily ZNP coordinator backup blueprint. |
| `blueprints/blueprint_danfoss_ally_configure_script.yaml` | Danfoss Ally configure script blueprint. |
| `blueprints/danfoss_ally_remote_temperature.yaml` | Danfoss Ally remote temperature blueprint. |
| `blueprints/danfoss_ally_remote_temperature_min_delay.yaml` | Danfoss Ally remote temperature with delay. |
| `blueprints/script_Thermometer_setReporting.yaml` | thermometer reporting blueprint. |
| `custom_components/zha_toolkit/.gitignore` | component-local ignore rules. |
| `custom_components/zha_toolkit/__init__.py` | integration setup and service dispatch. |
| `custom_components/zha_toolkit/_user.py` | user-provided handlers (not imported). |
| `custom_components/zha_toolkit/binds.py` | binding and group services. |
| `custom_components/zha_toolkit/brand/icon.png` | brand icon (png). |
| `custom_components/zha_toolkit/brand/icon@2x.png` | brand icon (2x png). |
| `custom_components/zha_toolkit/config_flow.py` | integration config flow. |
| `custom_components/zha_toolkit/const.py` | constants. |
| `custom_components/zha_toolkit/default.py` | default parameter handling. |
| `custom_components/zha_toolkit/ezsp.py` | EZSP coordinator services. |
| `custom_components/zha_toolkit/ezsp_backup.py` | EZSP coordinator backup. |
| `custom_components/zha_toolkit/groups.py` | group services. |
| `custom_components/zha_toolkit/ha.py` | Home Assistant helper services. |
| `custom_components/zha_toolkit/manifest` | legacy manifest kept for reference. |
| `custom_components/zha_toolkit/manifest.json` | integration manifest. |
| `custom_components/zha_toolkit/misc.py` | misc device services. |
| `custom_components/zha_toolkit/neighbours.py` | routes and neighbours services. |
| `custom_components/zha_toolkit/ota.py` | OTA notification service. |
| `custom_components/zha_toolkit/params.py` | service parameter handling. |
| `custom_components/zha_toolkit/scan_device.py` | device scan service. |
| `custom_components/zha_toolkit/services.yaml` | service UI descriptions. |
| `custom_components/zha_toolkit/translations/en.json` | English UI strings. |
| `custom_components/zha_toolkit/translations/zh-Hans.json` | Simplified Chinese UI strings. |
| `custom_components/zha_toolkit/translations/zh-Hant.json` | Traditional Chinese UI strings. |
| `custom_components/zha_toolkit/tuya.py` | Tuya-specific service. |
| `custom_components/zha_toolkit/utils.py` | shared helpers. |
| `custom_components/zha_toolkit/zcl_attr.py` | attribute read and write services. |
| `custom_components/zha_toolkit/zcl_cmd.py` | cluster command service. |
| `custom_components/zha_toolkit/zdo.py` | ZDO request services. |
| `custom_components/zha_toolkit/zha.py` | ZHA gateway access. |
| `custom_components/zha_toolkit/znp.py` | ZNP coordinator services. |
| `docs/SPECIFICATION.md` | project specification. |
| `examples/README.md` | examples index. |
| `examples/fetchOTAfw.sh` | OTA firmware fetch example. |
| `examples/images/service_basic_cluster.png` | read_basic_cluster service screenshot. |
| `examples/images/state_basic_cluster.png` | basic cluster state screenshot. |
| `examples/script_TRV_setTemperatureReporting.yaml` | TRV temperature reporting example. |
| `examples/script_Thermometer_setReporting.yaml` | thermometer reporting example. |
| `examples/script_configure_Lixee_reporting.yaml` | Lixee reporting example. |
| `examples/script_danfoss_ally_adaptation_run_init.yaml` | Danfoss Ally adaptation example. |
| `examples/script_danfoss_ally_configure.yaml` | Danfoss Ally configure example. |
| `examples/script_danfoss_ally_settime.yaml` | Danfoss Ally set time example. |
| `examples/script_read_basic_cluster.yaml` | read basic cluster example. |
| `examples/script_request_all_light_states.yaml` | request light states example. |
| `examples/script_set_last_seen.yaml` | set last seen example. |
| `examples/script_use_zha_devices.yaml` | use zha_devices example. |
| `examples/script_use_zha_devices_response.yaml` | zha_devices response example. |
| `examples/service_call_read_basic_cluster.yaml` | read basic cluster service call. |
| `hacs.json` | HACS store configuration. |
| `icon/icon.png` | repository icon (png). |
| `icon/icon@2x.png` | repository icon (2x png). |
| `images/ServiceResponse.png` | service response screenshot. |
| `images/service-config-ui.png` | service config UI screenshot. |
| `pyproject.toml` | tool configuration (yamlfix). |
| `resources/images/brand_icon.svg` | brand icon source (svg, kept for editing). |
| `resources/images/repository_icon.svg` | repository icon source (svg, kept for editing). |
| `requirements_test.txt` | test dependencies. |
| `scripts/installNoHacsFromZip.sh` | install without HACS from a zip. |
| `scripts/installNoHacsWithGit.sh` | install without HACS with git. |
| `scripts/run-tests.sh` | local check and test launcher. |
| `setup.cfg` | pytest, flake8, pylint and tool configuration. |
| `tests/README.md` | test suite instructions and caveats. |
| `tests/conftest.py` | test configuration and fixtures. |
| `tests/test_binds.py` | binding and group tests. |
| `tests/test_config_flow.py` | config flow tests. |
| `tests/test_misc_backup_import.py` | misc.backup import executor tests (issue #289). |
| `tests/test_misc_permit.py` | misc_permit pairing events tests. |
| `tests/test_reconfigure.py` | reconfigure service tests. |
| `tests/test_scan_device.py` | scan_device manufacturer code read tests (issue #403). |
| `tests/test_service_timeout.py` | service timeout tests. |
| `tests/test_translations.py` | translation completeness tests. |
| `tests/test_utils.py` | utils helper tests (isManf manufacturer sentinels). |
| `tests/test_zcl_attr.py` | attribute service handler tests. |
| `tests/test_zcl_cmd_group.py` | zcl_cmd group support tests. |
| `tests/test_zha_devices_response.py` | zha_devices response tests. |
| `tools/zha_toolkit_check/harness.py` | structural checks harness. |
