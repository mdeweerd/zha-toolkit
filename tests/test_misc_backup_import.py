"""Tests for misc.backup radio module import (issue #289).

Verifies that radio-specific modules (znp, ezsp) are imported via
async_add_import_executor_job, not directly on the event loop.  A direct
import triggers module-level zigpy_znp.tools.* imports which perform
blocking importlib metadata reads on the event loop.
"""

import inspect
from unittest import mock

import pytest

from custom_components.zha_toolkit import misc
from custom_components.zha_toolkit import utils as u


def _make_app(radio_type: u.RadioType) -> mock.Mock:
    """Build a mock app that reports the given radio type."""
    app = mock.Mock()
    if radio_type == u.RadioType.ZNP:
        app._znp = mock.Mock()
    elif radio_type == u.RadioType.EZSP:
        app._ezsp = mock.Mock()
    return app


@pytest.mark.asyncio
async def test_backup_imports_znp_via_executor(hass):
    """ZNP backup must import the znp module inside the import executor.

    Before the fix, `from . import znp` ran on the event loop, triggering
    znp.py module-level `from zigpy_znp.tools.network_backup import ...`
    which blocks on importlib metadata reads (issue #289).
    """
    app = _make_app(u.RadioType.ZNP)
    listener = mock.Mock()
    listener.hass = hass

    imported: list[str] = []

    async def _fake_executor(fn, name):
        imported.append(name)
        mod = mock.Mock()
        mod.znp_backup = mock.AsyncMock()
        mod.znp_nvram_backup = mock.AsyncMock()
        return mod

    with (
        mock.patch.object(u, "get_radiotype", return_value=u.RadioType.ZNP),
        mock.patch.object(u, "get_hass", return_value=hass),
        mock.patch.object(
            hass,
            "async_add_import_executor_job",
            side_effect=_fake_executor,
        ) as mock_executor,
    ):
        await misc.backup(app, listener, None, "backup", None, None, {}, {})

    mock_executor.assert_called_once()
    assert imported == ["znp"], (
        "znp module must be imported via async_add_import_executor_job, "
        f"got: {imported}"
    )


@pytest.mark.asyncio
async def test_backup_imports_ezsp_via_executor(hass):
    """EZSP backup must import the ezsp module inside the import executor."""
    app = _make_app(u.RadioType.EZSP)
    listener = mock.Mock()
    listener.hass = hass

    imported: list[str] = []

    async def _fake_executor(fn, name):
        imported.append(name)
        mod = mock.Mock()
        mod.ezsp_backup = mock.AsyncMock()
        return mod

    with (
        mock.patch.object(u, "get_radiotype", return_value=u.RadioType.EZSP),
        mock.patch.object(u, "get_hass", return_value=hass),
        mock.patch.object(
            hass,
            "async_add_import_executor_job",
            side_effect=_fake_executor,
        ) as mock_executor,
    ):
        await misc.backup(app, listener, None, "backup", None, None, {}, {})

    mock_executor.assert_called_once()
    assert imported == ["ezsp"], (
        "ezsp module must be imported via async_add_import_executor_job, "
        f"got: {imported}"
    )


@pytest.mark.asyncio
async def test_backup_rejects_unsupported_radio(hass):
    """Backup raises ValueError for unsupported radio types."""
    app = mock.Mock()
    listener = mock.Mock()
    listener.hass = hass

    with (
        mock.patch.object(
            u, "get_radiotype", return_value=u.RadioType.UNKNOWN
        ),
        mock.patch.object(u, "get_hass", return_value=hass),
    ):
        with pytest.raises(ValueError, match="not supported for backup"):
            await misc.backup(
                app, listener, None, "backup", None, None, {}, {}
            )


def test_backup_source_uses_executor_not_direct_import():
    """Statically verify misc.py has no direct 'from . import znp/ezsp'.

    Regression guard: if someone reverts the fix and puts back a direct
    lazy import on the event loop, this test fails.
    """
    source = inspect.getsource(misc.backup)

    assert "from . import znp" not in source, (
        "Direct 'from . import znp' on the event loop blocks on "
        "zigpy_znp.tools.* importlib metadata reads (issue #289)"
    )
    assert "from . import ezsp" not in source, (
        "Direct 'from . import ezsp' on the event loop can block on "
        "bellows submodule imports"
    )
    assert "async_add_import_executor_job" in source, (
        "Radio module imports must go through async_add_import_executor_job"
    )
