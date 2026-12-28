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


@pytest.fixture(autouse=True, scope="session")
def mock_bluetooth_adapters() -> Generator[None, None, None]:
    """No-op override: the upstream fixture patches
    habluetooth.util.recover_adapter, which was renamed to
    recover_adapter_with_result in habluetooth 10.x. The zha-toolkit tests
    mock the Zigbee layer and never touch bluetooth."""
    yield


@pytest.fixture(autouse=True)
def configure_event_loop() -> None:
    """No-op override: the upstream fixture is an async function declared
    with @pytest.fixture (not @pytest_asyncio.fixture), which pytest-asyncio
    strict mode refuses to handle. The zha-toolkit tests manage their own
    event loops via asyncio.run()."""


@pytest.fixture(autouse=True, scope="session")
def configure_session_event_loop() -> None:
    """No-op override: same reason as configure_event_loop."""


@pytest.fixture(autouse=True, scope="session")
def mock_zeroconf_resolver() -> Generator[None, None, None]:
    """No-op override: async session fixture that pytest-asyncio strict mode
    may not handle. The zha-toolkit tests do not use zeroconf."""
    yield


@pytest.fixture(autouse=True, scope="session")
def mock_network() -> Generator[None, None, None]:
    """No-op override: patches the socket layer. The zha-toolkit tests mock
    the Zigbee layer and never open real network connections."""
    yield


@pytest.fixture(autouse=True, scope="session")
def mock_get_source_ip() -> Generator[None, None, None]:
    """No-op override: patches network source IP detection. Not needed for
    Zigbee-layer mock tests."""
    yield
