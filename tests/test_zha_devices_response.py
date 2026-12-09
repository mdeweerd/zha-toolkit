"""Regression test for issue #288.

The example ``examples/script_use_zha_devices_response.yaml`` uses::

    repeat:
      for_each: "{{ dev_data.devices }}"

HA renders that template with ``Template.async_render(parse_result=True)``:
the rendered string is passed through ``ast.literal_eval``.  The
``zha_devices`` response used to contain non-literal values (zigpy's
zigbee_signature object, the DeviceType enum), whose ``str()`` is not a
Python literal, so ``literal_eval`` failed and a plain *string* was
returned -- making ``for_each`` abort with
"Error: Repeat 'for_each' must be a list of items".

This test calls the real ``zha_toolkit.zha_devices`` service with fake
device proxies whose ``zha_device_info`` mimics the HA core shape
(including non-literal values), then renders the response exactly like
HA's script ``repeat`` does and asserts the result is a real list.
"""

from enum import Enum
from unittest import mock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import zha_toolkit as toolkit
from custom_components.zha_toolkit.const import DOMAIN


class _DeviceType(Enum):
    """Mimics zigpy's DeviceType enum (a non-literal value)."""

    END_DEVICE = 2


# str() of a plain object is not a Python literal; mimics zigpy's
# zigbee_signature object as found in zha_device_info
_SIGNATURE_OBJECT = object()


def _fake_device_info(ieee: str, name: str) -> dict:
    """Mimic HA core zha_device_info, including non-literal values."""
    return {
        "ieee": ieee,
        "nwk": 0x1234,
        "manufacturer": "FakeManuf",
        "model": "FakeModel",
        "name": name,
        "quirk_applied": False,
        "quirk_class": "fake.Quirk",
        "manufacturer_code": 4476,
        "power_source": "Battery",
        "lqi": 100,
        "rssi": -60,
        "last_seen": "2025-01-01T00:00:00+00:00",
        "available": True,
        "device_type": _DeviceType.END_DEVICE,  # enum -- NOT a literal
        "user_given_name": name,
        "device_reg_id": "fake-reg-id",
        "area_id": "kitchen",
        "signature": _SIGNATURE_OBJECT,  # object -- NOT a literal
        "endpoints": {1: {"profile_id": 260}},
    }


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom integrations in all tests."""
    yield


def _make_listener(hass: HomeAssistant, infos: list[dict]) -> mock.Mock:
    """Fake ZHA gateway proxy exposing device_proxies like HA core does."""
    listener = mock.Mock()
    proxies = {}
    for idx, info in enumerate(infos):
        proxy = mock.Mock()
        proxy.zha_device_info = info
        proxies[f"proxy{idx}"] = proxy
    listener.device_proxies = proxies
    # default.py runs the handler import via listener.hass
    listener.hass = hass
    return listener


@pytest.mark.asyncio
async def test_zha_devices_response_usable_in_repeat_for_each(
    hass: HomeAssistant,
):
    """for_each: "{{ dev_data.devices }}" must render to a real list."""
    hass.data["zha"] = mock.Mock()
    entry = MockConfigEntry(
        domain=DOMAIN, title="ZHA Toolkit", unique_id=DOMAIN, data={}
    )

    infos = [
        _fake_device_info("00:11:22:33:44:55:66:77", "Device One"),
        _fake_device_info("00:11:22:33:44:55:66:78", "Device Two"),
    ]
    listener = _make_listener(hass, infos)
    gateway = mock.Mock()
    gateway.application_controller = mock.Mock()

    with (
        mock.patch.object(toolkit.u, "get_zha_gateway", return_value=gateway),
        mock.patch.object(
            toolkit.u, "get_zha_gateway_hass", return_value=listener
        ),
        mock.patch.object(
            toolkit.u,
            "get_ieee",
            new_callable=mock.AsyncMock,
            return_value=None,
        ),
        mock.patch.object(
            toolkit.u,
            "get_radio_version",
            new_callable=mock.AsyncMock,
            return_value="test",
        ),
        mock.patch.object(
            toolkit.u,
            "getVersion",
            new_callable=mock.AsyncMock,
            return_value="test",
        ),
        mock.patch.object(toolkit.u, "getZigpyVersion", return_value="test"),
    ):
        assert await toolkit.async_setup_entry(hass, entry) is True
        assert hass.services.has_service(DOMAIN, "zha_devices")

        resp = await hass.services.async_call(
            DOMAIN, "zha_devices", {}, blocking=True, return_response=True
        )

    # The service response itself must expose devices as a list of dicts
    assert isinstance(resp["devices"], list)
    assert len(resp["devices"]) == 2
    assert all(isinstance(d, dict) for d in resp["devices"])

    # Reproduce exactly what HA script `repeat: for_each:` does:
    # Template.async_render(parse_result=True) renders the template to a
    # string and applies ast.literal_eval to it.  Non-literal values make
    # literal_eval fail, so a plain STRING is returned and for_each aborts
    # with "must be a list of items".
    template = Template("{{ dev_data.devices }}", hass)
    items = template.async_render({"dev_data": resp})
    assert isinstance(items, list), (
        "for_each would fail: '{{ dev_data.devices }}' rendered to "
        f"{type(items).__name__}, not a list"
    )
    assert len(items) == 2
    assert items[0]["name"] == "Device One"
    assert items[1]["name"] == "Device Two"
