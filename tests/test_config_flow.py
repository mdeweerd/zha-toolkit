"""Tests for the ZHA Toolkit config flow and config entry setup/unload.

Covers issues #345 and #14: UI-based setup with YAML migration,
the single-instance guard, and dynamic service registration/removal.
"""

from unittest import mock

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import zha_toolkit as toolkit
from custom_components.zha_toolkit.const import DOMAIN

TITLE = "ZHA Toolkit"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading of custom integrations in all tests."""
    yield


def _mock_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title=TITLE, unique_id=DOMAIN, data={}
    )


@pytest.mark.asyncio
async def test_user_flow_shows_form_and_creates_entry(hass: HomeAssistant):
    """A user-initiated flow shows a confirmation form, then creates."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {}
    )
    await hass.async_block_till_done()
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result.get("domain", result["handler"]) == DOMAIN
    assert result["data"] == {}


@pytest.mark.asyncio
async def test_second_user_flow_aborts_already_configured(
    hass: HomeAssistant,
):
    """Only a single instance is allowed (issue #345)."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {}
    )
    await hass.async_block_till_done()
    assert result["type"] == FlowResultType.CREATE_ENTRY

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.asyncio
async def test_import_flow_creates_entry_and_second_aborts(
    hass: HomeAssistant,
):
    """YAML import creates an entry; a second import aborts."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_IMPORT},
        data={},
    )
    await hass.async_block_till_done()
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result.get("domain", result["handler"]) == DOMAIN
    assert result["data"] == {}

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_IMPORT},
        data={},
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.asyncio
async def test_setup_entry_registers_services(hass: HomeAssistant):
    """async_setup_entry registers all toolkit services."""
    hass.data["zha"] = mock.Mock()
    entry = _mock_entry()
    assert await toolkit.async_setup_entry(hass, entry) is True
    assert hass.services.has_service(DOMAIN, "execute")
    for service in toolkit.SERVICE_SCHEMAS:
        assert hass.services.has_service(DOMAIN, service)
    assert hass.data[DOMAIN]["services_registered"] is True


@pytest.mark.asyncio
async def test_setup_entry_twice_registers_services_once(hass: HomeAssistant):
    """Calling async_setup_entry twice must not double-register."""
    hass.data["zha"] = mock.Mock()
    entry = _mock_entry()
    with mock.patch.object(
        toolkit, "register_services", wraps=toolkit.register_services
    ) as spy:
        assert await toolkit.async_setup_entry(hass, entry) is True
        assert await toolkit.async_setup_entry(hass, entry) is True
    assert spy.await_count == 1
    assert hass.services.has_service(DOMAIN, "execute")


@pytest.mark.asyncio
async def test_yaml_and_entry_register_services_once(hass: HomeAssistant):
    """YAML async_setup plus a config entry registers services only once."""
    hass.data["zha"] = mock.Mock()
    with mock.patch.object(
        toolkit, "register_services", wraps=toolkit.register_services
    ) as spy:
        assert await toolkit.async_setup(hass, {DOMAIN: {}}) is True
        assert await toolkit.async_setup_entry(hass, _mock_entry()) is True
    assert spy.await_count == 1
    assert hass.services.has_service(DOMAIN, "execute")


@pytest.mark.asyncio
async def test_setup_entry_without_zha_skips_registration(
    hass: HomeAssistant,
):
    """Without hass.data['zha'], setup logs an error but returns True."""
    entry = _mock_entry()
    assert await toolkit.async_setup_entry(hass, entry) is True
    assert not hass.services.has_service(DOMAIN, "execute")


@pytest.mark.asyncio
async def test_yaml_setup_creates_entry_and_survives_restart(
    hass: HomeAssistant,
):
    """End-to-end user scenario: the legacy 'zha_toolkit:' YAML block must
    create a config entry via the import flow, and the entry must keep the
    toolkit enabled after the YAML block is removed and HA restarts."""
    hass.data["zha"] = mock.Mock()

    # First boot with the legacy YAML block present
    assert await toolkit.async_setup(hass, {DOMAIN: {}}) is True
    await hass.async_block_till_done()

    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].unique_id == DOMAIN

    # Simulated restart without the YAML block: no new entry is created,
    # the existing one is kept
    assert await toolkit.async_setup(hass, {}) is True
    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    assert entries[0].unique_id == DOMAIN

    # The persisted entry keeps the toolkit enabled
    entry = entries[0]
    assert await toolkit.async_setup_entry(hass, entry) is True
    assert hass.services.has_service(DOMAIN, "execute")
    for service in list(toolkit.SERVICE_SCHEMAS)[:3]:
        assert hass.services.has_service(DOMAIN, service)


@pytest.mark.asyncio
async def test_unload_entry_removes_services(hass: HomeAssistant):
    """async_unload_entry removes all toolkit services (issue #14)."""
    hass.data["zha"] = mock.Mock()
    entry = _mock_entry()
    assert await toolkit.async_setup_entry(hass, entry) is True
    assert hass.services.has_service(DOMAIN, "execute")

    assert await toolkit.async_unload_entry(hass, entry) is True
    for service in toolkit.SERVICE_SCHEMAS:
        assert not hass.services.has_service(DOMAIN, service)
    assert hass.data[DOMAIN]["services_registered"] is False
