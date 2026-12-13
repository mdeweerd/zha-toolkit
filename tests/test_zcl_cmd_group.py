"""Tests for the `zcl_cmd` group target (issue #281)."""

from unittest import mock

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import zha_toolkit as toolkit
from custom_components.zha_toolkit import zcl_cmd
from custom_components.zha_toolkit.const import DOMAIN

IEEE = "00:0d:6f:00:05:7d:2d:34"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom integrations in all tests."""
    yield


def _mock_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="ZHA Toolkit", unique_id=DOMAIN, data={}
    )


def _group_params() -> dict:
    """Default handler parameters for a group command."""
    return {
        toolkit.p.EVT_SUCCESS: None,
        toolkit.p.EVT_FAIL: None,
        toolkit.p.EVT_DONE: None,
        toolkit.p.FAIL_EXCEPTION: False,
        toolkit.p.CLUSTER_ID: 6,
        toolkit.p.CMD_ID: 0,
        toolkit.p.EP_ID: None,
        toolkit.p.DIR: 0,
        toolkit.p.MANF: None,
        toolkit.p.TRIES: 1,
        toolkit.p.EXPECT_REPLY: True,
        toolkit.p.ARGS: [],
        toolkit.p.KWARGS: {},
    }


def _mock_cluster():
    """A mock group cluster with an empty command table."""
    cluster = mock.MagicMock()
    cluster.server_commands = {}
    cluster.command = mock.AsyncMock(return_value="sent")
    return cluster


def _mock_group(cluster):
    """A mock zigpy group exposing a single cluster 6."""
    group = mock.Mock()
    group.group_id = 0x0012
    group.name = "Test group"
    group.endpoint = {6: cluster}
    return group


def test_get_group_by_id():
    """get_group resolves numeric and hexadecimal group ids."""
    group = mock.Mock()
    app = mock.Mock()
    app.groups = {0x0012: group}
    assert toolkit.u.get_group(app, mock.Mock(), 0x0012) is group
    assert toolkit.u.get_group(app, mock.Mock(), "0x0012") is group


def test_get_group_by_name():
    """get_group resolves a group by its name."""
    group = mock.Mock()
    group.name = "Living room"
    app = mock.Mock()
    app.groups = {0x0012: group}
    assert toolkit.u.get_group(app, mock.Mock(), "Living room") is group


def test_get_group_unknown_id_raises():
    """get_group raises for an unknown group id."""
    app = mock.Mock()
    app.groups = {}
    with pytest.raises(ValueError, match="Unknown group"):
        toolkit.u.get_group(app, mock.Mock(), 0x0012)


def test_get_group_by_entity_id():
    """get_group resolves a ZHA group entity id."""
    group = mock.Mock()
    app = mock.Mock()
    app.groups = {0x0012: group}

    entry = mock.Mock()
    entry.domain = "switch"
    entry.unique_id = "switch_zha_group_0x0012"
    registry = mock.Mock()
    registry.async_get.return_value = entry

    with mock.patch(
        "homeassistant.helpers.entity_registry.async_get",
        return_value=registry,
    ):
        result = toolkit.u.get_group(app, mock.Mock(), "switch.group")
    assert result is group


def test_get_group_entity_id_not_a_group_raises():
    """A non-group entity id does not resolve to a group."""
    app = mock.Mock()
    app.groups = {}

    entry = mock.Mock()
    entry.domain = "switch"
    entry.unique_id = "5c:02:72:ff:fe:5d:aa:bb-18"
    registry = mock.Mock()
    registry.async_get.return_value = entry

    with mock.patch(
        "homeassistant.helpers.entity_registry.async_get",
        return_value=registry,
    ):
        with pytest.raises(ValueError, match="Unknown group reference"):
            toolkit.u.get_group(app, mock.Mock(), "switch.my_switch")


@pytest.mark.asyncio
async def test_zcl_cmd_group_handler():
    """The group branch sends through the group cluster."""
    cluster = _mock_cluster()
    group = _mock_group(cluster)
    app = mock.Mock()
    app.groups = {0x0012: group}

    service = mock.Mock()
    service.data = {"group": 0x0012}

    event_data: dict = {}
    await zcl_cmd.zcl_cmd(
        app,
        mock.Mock(),
        None,
        "zcl_cmd",
        None,
        service,
        _group_params(),
        event_data,
    )

    cluster.command.assert_awaited_once_with(
        0, manufacturer=None, expect_reply=True, tries=1
    )
    assert event_data["group"] == {
        "group_id": 0x0012,
        "name": "Test group",
    }
    assert event_data["cmd_reply"] == "sent"
    # The injected dummy command definition is removed again
    assert 0 not in cluster.server_commands


@pytest.mark.asyncio
async def test_zcl_cmd_group_and_ieee_raises():
    """Providing both ieee and group is rejected."""
    service = mock.Mock()
    service.data = {"group": 0x0012}
    with pytest.raises(ValueError, match="not both"):
        await zcl_cmd.zcl_cmd(
            mock.Mock(),
            mock.Mock(),
            IEEE,
            "zcl_cmd",
            None,
            service,
            _group_params(),
            {},
        )


@pytest.mark.asyncio
async def test_zcl_cmd_unknown_group_raises():
    """An unknown group reference fails the handler."""
    app = mock.Mock()
    app.groups = {}
    service = mock.Mock()
    service.data = {"group": "missing"}
    with pytest.raises(ValueError, match="Unknown group"):
        await zcl_cmd.zcl_cmd(
            app,
            mock.Mock(),
            None,
            "zcl_cmd",
            None,
            service,
            _group_params(),
            {},
        )


async def _call_zcl_cmd(hass, gateway, gateway_hass, params, data):
    """Patch the toolkit plumbing and call the service."""
    with (
        mock.patch.object(
            toolkit.u, "get_zha_gateway", return_value=gateway
        ),
        mock.patch.object(
            toolkit.u, "get_zha_gateway_hass", return_value=gateway_hass
        ),
        mock.patch.object(
            toolkit.u, "get_ieee", new_callable=mock.AsyncMock
        ) as get_ieee,
        mock.patch.object(
            toolkit.u, "getVersion", new_callable=mock.AsyncMock
        ) as get_version,
        mock.patch.object(toolkit.u, "getZigpyVersion", return_value="test"),
        mock.patch.object(
            toolkit.u, "get_radio_version", new_callable=mock.AsyncMock
        ) as get_radio_version,
        mock.patch.object(toolkit.u, "extractParams", return_value=params),
        mock.patch.object(toolkit.u, "get_hass", return_value=hass),
    ):
        get_ieee.return_value = None
        get_version.return_value = "test"
        get_radio_version.return_value = "test"

        await hass.services.async_call(DOMAIN, "zcl_cmd", data, blocking=True)
        await hass.async_block_till_done()


@pytest.mark.asyncio
async def test_zcl_cmd_group_service(hass: HomeAssistant):
    """The zcl_cmd service accepts a group instead of ieee."""
    hass.data["zha"] = mock.Mock()
    assert await toolkit.async_setup_entry(hass, _mock_entry()) is True

    cluster = _mock_cluster()
    group = _mock_group(cluster)
    gateway = mock.Mock()
    gateway.application_controller.groups = {0x0012: group}
    gateway_hass = mock.Mock()
    gateway_hass.hass = hass

    await _call_zcl_cmd(
        hass,
        gateway,
        gateway_hass,
        _group_params(),
        {"group": "0x0012", "cluster": 6, "cmd": 0},
    )

    cluster.command.assert_awaited_once_with(
        0, manufacturer=None, expect_reply=True, tries=1
    )
    assert 0 not in cluster.server_commands
