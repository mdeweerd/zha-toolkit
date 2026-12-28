"""Tests for the `misc_permit` service (issue #234)."""

from unittest import mock

import pytest
from homeassistant.core import Event, HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import zha_toolkit as toolkit
from custom_components.zha_toolkit import misc
from custom_components.zha_toolkit.const import DOMAIN

IEEE = "00:0d:6f:00:05:7d:2d:34"

EVENT_STARTED = "zha_toolkit_pairing_started"
EVENT_JOINED = "zha_toolkit_device_joined"
EVENT_STOPPED = "zha_toolkit_pairing_stopped"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom integrations in all tests."""
    yield


def _mock_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="ZHA Toolkit", unique_id=DOMAIN, data={}
    )


def _default_params() -> dict:
    return {
        toolkit.p.EVT_SUCCESS: None,
        toolkit.p.EVT_FAIL: None,
        toolkit.p.EVT_DONE: None,
        toolkit.p.FAIL_EXCEPTION: False,
    }


def test_misc_permit_declared():
    """S.MISC_PERMIT is declared as a toolkit service."""
    assert toolkit.S.MISC_PERMIT == "misc_permit"
    assert toolkit.S.MISC_PERMIT in toolkit.SERVICE_SCHEMAS


def test_misc_permit_dispatches_to_misc_module():
    """misc_permit resolves to module misc, method misc_permit."""
    assert toolkit.S.MISC_PERMIT not in toolkit.CMD_TO_INTERNAL_MAP
    assert hasattr(misc, "misc_permit")


@pytest.mark.asyncio
async def test_pairing_events_listener(hass: HomeAssistant):
    """_PairingEvents forwards joins only while the window is open."""
    events: list[Event] = []
    hass.bus.async_listen(EVENT_JOINED, events.append)

    pairing = misc._PairingEvents(hass)

    dev = mock.Mock()
    dev.ieee = IEEE
    dev.nwk = 0x604E

    pairing.device_joined(dev)
    assert not events
    assert pairing.joined == []

    pairing.active = True
    pairing.device_joined(dev)
    await hass.async_block_till_done()
    assert len(events) == 1
    assert events[0].data == {"ieee": IEEE, "nwk": 0x604E}
    assert pairing.joined == [{"ieee": IEEE, "nwk": 0x604E}]

    # A second announcement of the same device is not listed twice
    pairing.device_joined(dev)
    await hass.async_block_till_done()
    assert len(events) == 2
    assert len(pairing.joined) == 1


async def _call_misc_permit(hass, gateway, gateway_hass, params, data):
    """Patch the toolkit plumbing and call the service."""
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
    ):
        get_ieee.return_value = None
        get_version.return_value = "test"
        get_radio_version.return_value = "test"

        await hass.services.async_call(
            DOMAIN, "misc_permit", data, blocking=True
        )
        await hass.async_block_till_done()


@pytest.mark.asyncio
async def test_misc_permit_starts_window(hass: HomeAssistant):
    """Calling the service opens the window and fires started."""
    hass.data["zha"] = mock.Mock()
    assert await toolkit.async_setup_entry(hass, _mock_entry()) is True

    gateway = mock.Mock()
    gateway.application_controller.permit = mock.AsyncMock()
    gateway.application_controller.zha_toolkit_pairing = None
    gateway_hass = mock.Mock()
    gateway_hass.hass = hass

    events: list[Event] = []
    hass.bus.async_listen(EVENT_STARTED, events.append)

    await _call_misc_permit(
        hass, gateway, gateway_hass, _default_params(), {"command_data": 30}
    )

    app = gateway.application_controller
    app.permit.assert_awaited_once_with(30, node=None)
    assert len(events) == 1
    assert events[0].data["duration"] == 30
    assert events[0].data["node"] is None
    assert events[0].data["joined"] == []

    # Cancel the pending timer so the test leaves nothing behind
    app.zha_toolkit_pairing["timer"]()


@pytest.mark.asyncio
async def test_misc_permit_zero_closes_window(hass: HomeAssistant):
    """command_data 0 closes an active window and deactivates the listener."""
    hass.data["zha"] = mock.Mock()
    assert await toolkit.async_setup_entry(hass, _mock_entry()) is True

    gateway = mock.Mock()
    gateway.application_controller.permit = mock.AsyncMock()
    gateway.application_controller.zha_toolkit_pairing = None
    gateway_hass = mock.Mock()
    gateway_hass.hass = hass

    started: list[Event] = []
    stopped: list[Event] = []
    joined: list[Event] = []
    hass.bus.async_listen(EVENT_STARTED, started.append)
    hass.bus.async_listen(EVENT_STOPPED, stopped.append)
    hass.bus.async_listen(EVENT_JOINED, joined.append)

    app = gateway.application_controller

    # Open a window first so the listener is active
    await _call_misc_permit(
        hass, gateway, gateway_hass, _default_params(), {"command_data": 60}
    )
    assert len(started) == 1

    pairing = app.zha_toolkit_pairing["listener"]
    assert pairing.active is True

    # Joins are forwarded while the window is open
    dev = mock.Mock()
    dev.ieee = IEEE
    dev.nwk = 0x604E
    pairing.device_joined(dev)
    await hass.async_block_till_done()
    assert len(joined) == 1

    # Close the window
    await _call_misc_permit(
        hass, gateway, gateway_hass, _default_params(), {"command_data": 0}
    )

    app.permit.assert_awaited_with(0, node=None)
    assert len(stopped) == 1
    assert stopped[0].data["duration"] == 0
    assert pairing.active is False

    # Joins are no longer forwarded after closing
    pairing.device_joined(dev)
    await hass.async_block_till_done()
    assert len(joined) == 1
