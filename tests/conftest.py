"""Test configuration for zha_toolkit tests."""

from collections.abc import Generator

import pytest
import pytest_asyncio
from pytest_homeassistant_custom_component.plugins import hass as _phacc_hass

# pytest-homeassistant-custom-component defines `hass` as a plain
# @pytest.fixture wrapping an async generator. With asyncio_mode=strict,
# pytest-asyncio only handles fixtures declared via @pytest_asyncio.fixture,
# so re-register the same fixture function as an asyncio fixture.
hass = pytest_asyncio.fixture(_phacc_hass._get_wrapped_function())


@pytest.fixture(autouse=True)
def enable_event_loop_debug() -> None:
    """No-op override: the upstream fixture calls asyncio.get_event_loop(),
    which raises on Python 3.13 when no loop is set in the main thread."""


@pytest.fixture(autouse=True)
def verify_cleanup() -> Generator[None, None, None]:
    """No-op override: the upstream fixture calls asyncio.get_event_loop(),
    which raises on Python 3.13 once the test loop has been closed."""
    yield
