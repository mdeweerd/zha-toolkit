"""Tests for the `reconfigure` service (issue #311).

Covers the registration of `zha_toolkit.reconfigure` as the
action/automation-callable equivalent of the ZHA "Reconfigure" device
action, and that calling it performs the same re-interview as
`misc_reinterview`.
"""

from unittest import mock

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import zha_toolkit as toolkit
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


def test_reconfigure_in_service_schemas():
    """S.RECONFIGURE is declared as a toolkit service schema."""
    assert toolkit.S.RECONFIGURE == "reconfigure"
    assert toolkit.S.RECONFIGURE in toolkit.SERVICE_SCHEMAS


def test_reconfigure_mapped_to_misc_module():
    """The reconfigure service dispatches to misc.reconfigure."""
    assert toolkit.CMD_TO_INTERNAL_MAP[toolkit.S.RECONFIGURE] == [
        "misc",
        "reconfigure",
    ]


@pytest.mark.asyncio
async def test_setup_entry_registers_reconfigure(hass: HomeAssistant):
    """async_setup_entry registers zha_toolkit.reconfigure."""
    hass.data["zha"] = mock.Mock()
    assert await toolkit.async_setup_entry(hass, _mock_entry()) is True
    assert hass.services.has_service(DOMAIN, "reconfigure")


@pytest.mark.asyncio
async def test_reconfigure_service_calls_reinterview(hass: HomeAssistant):
    """Calling zha_toolkit.reconfigure runs Device.reinterview()."""
    hass.data["zha"] = mock.Mock()
    assert await toolkit.async_setup_entry(hass, _mock_entry()) is True

    gateway = mock.Mock()
    gateway_hass = mock.Mock()
    gateway_hass.hass = hass
    dev = mock.Mock()
    dev.ieee = IEEE
    dev.reinterview = mock.AsyncMock()

    params = {
        toolkit.p.EVT_SUCCESS: None,
        toolkit.p.EVT_FAIL: None,
        toolkit.p.EVT_DONE: None,
        toolkit.p.FAIL_EXCEPTION: False,
    }

    with (
        mock.patch.object(toolkit.u, "get_zha_gateway", return_value=gateway),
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
        mock.patch.object(
            toolkit.u, "get_device", new_callable=mock.AsyncMock
        ) as get_device,
    ):
        get_ieee.return_value = IEEE
        get_version.return_value = "test"
        get_radio_version.return_value = "test"
        get_device.return_value = dev

        await hass.services.async_call(
            DOMAIN, "reconfigure", {"ieee": IEEE}, blocking=True
        )
        await hass.async_block_till_done()

    get_device.assert_awaited_once()
    dev.reinterview.assert_awaited_once()
