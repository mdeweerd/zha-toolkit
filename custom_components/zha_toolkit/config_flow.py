"""Config flow for the ZHA Toolkit integration.

Supports UI setup (single instance) and import of the legacy
'zha_toolkit:' block from configuration.yaml.
"""

import logging
from typing import Any, Optional

import voluptuous as vol
from homeassistant import config_entries

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class ZhaToolkitCustomConfigFlow(
    config_entries.ConfigFlow, domain=DOMAIN
):  # type: ignore[call-arg]
    """ZHA Toolkit custom config flow."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(
        self, user_input: Optional[dict[str, Any]] = None
    ):
        """Handle a flow initiated by the user in the UI."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        if user_input is not None:
            return self.async_create_entry(title="ZHA Toolkit", data={})

        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))

    async def async_step_import(self, import_data: dict[str, Any]):
        """Handle import of the legacy YAML configuration."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(title="ZHA Toolkit", data={})
