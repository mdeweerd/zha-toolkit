import asyncio
import importlib
import logging

import zigpy.types as t
from zigpy.exceptions import ControllerException, DeliveryError

from . import utils as u
from .params import INTERNAL_PARAMS as p

LOGGER = logging.getLogger(__name__)


async def get_routes(
    app, listener, ieee, cmd, data, service, params, event_data
):
    LOGGER.debug("getting routes command: %s", service)

    for dev in app.devices.values():
        if hasattr(dev, "relays"):
            status = f"has routes: {dev.relays}"
        else:
            status = "doesn't have routes"
        LOGGER.debug("Device %s/%s %s", dev.nwk, dev.model, status)

    LOGGER.debug("finished device get_routes")


async def backup(app, listener, ieee, cmd, data, service, params, event_data):
    """Backup Coordinator Configuration."""

    radio_type = u.get_radiotype(app)
    hass = u.get_hass(listener)
    package = __package__

    def _import_module(name: str):
        return importlib.import_module(f".{name}", package=package)

    if radio_type == u.RadioType.ZNP:
        znp = await hass.async_add_import_executor_job(_import_module, "znp")

        await znp.znp_backup(
            app,
            listener,
            ieee,
            cmd,
            data,
            service,
            event_data=event_data,
            params=params,
        )
        await znp.znp_nvram_backup(
            app,
            listener,
            ieee,
            cmd,
            data,
            service,
            event_data=event_data,
            params=params,
        )
    elif radio_type == u.RadioType.EZSP:
        ezsp = await hass.async_add_import_executor_job(_import_module, "ezsp")

        await ezsp.ezsp_backup(
            app,
            listener,
            ieee,
            cmd,
            data,
            service,
            event_data=event_data,
            params=params,
        )
    else:
        raise ValueError(f"Radio type {radio_type} not supported for backup")


async def handle_join(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Rediscover a device.
    ieee -- ieee of the device
    data -- nwk of the device in decimal format
    """
    LOGGER.debug("running 'handle_join' command: %s", service)
    if ieee is None:
        LOGGER.debug("Provide 'ieee' parameter for %s", cmd)
        raise ValueError("ieee parameter missing")

    dev = await u.get_device(app, listener, ieee)

    if data is None:
        if dev is None:
            LOGGER.debug(
                f"Device {ieee!r} missing in device table, provide NWK address"
            )
            raise ValueError(f"Missing NWK for unknown device '{ieee}'")

        data = dev.nwk

    # Handle join will initialize the device if it isn't yet, otherwise
    # only scan groups
    # misc_reinitialise is more complete

    event_data["result"] = app.handle_join(u.str2int(data), ieee, None)


async def misc_reinitialize(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Reinitialize a device, rediscover endpoints
    ieee -- ieee of the device
    """
    if ieee is None:
        msg = f"Provide 'ieee' parameter for {cmd}"
        LOGGER.debug(msg)
        raise ValueError(ieee)

    dev = await u.get_device(app, listener, ieee)
    LOGGER.debug(f"{ieee!r} - Set initialisations=False, call handle_join")
    # dev.has_non_zdo_endpoints = False  # Force rescan
    # Can't set: dev.non_zdo_endpoints = False  # Force rescan
    dev.endpoints = {0: dev.zdo}  # Force rescan

    # dev._znp = u.get_radio(app)
    # dev.node_desc = None  # Force rescan

    dev.all_endpoint_init = False  # Force rescan
    dev.model = None  # Force rescan
    dev.manufacturer = None  # Force rescan
    # event_data["result"] = await dev.schedule_initialize()
    event_data["result"] = await dev.initialize()


async def rejoin(app, listener, ieee, cmd, data, service, params, event_data):
    """Leave and rejoin command.
    data -- device ieee to allow joining through
    ieee -- ieee of the device to leave and rejoin
    """
    if ieee is None:
        LOGGER.error("missing ieee")
        return
    LOGGER.debug("running 'rejoin' command: %s", service)
    src = await u.get_device(app, listener, ieee)

    if data is None:
        await app.permit()
    else:
        await app.permit(node=await u.get_ieee(app, listener, data))

    method = 1
    res = None

    if method == 0:
        # Works on HA 2021.12.10 & ZNP - rejoin is 1:
        res = await u.retry_wrapper(
            src.zdo.request, 0x0034, src.ieee, 0x01, params[p.TRIES]
        )
    elif method == 1:
        # Works on ZNP but apparently not on bellows:
        triesToGo = params[p.TRIES]
        tryIdx = 0
        event_data["success"] = False
        while triesToGo >= 1:
            triesToGo = triesToGo - 1
            tryIdx += 1
            try:
                LOGGER.debug(f"Leave with rejoin - try {tryIdx}")
                res = await src.zdo.leave(remove_children=False, rejoin=True)
                event_data["success"] = True
                triesToGo = 0  # Stop loop
                # event_data["success"] = (
                #     resf[0][0].status == f.Status.SUCCESS
                # )
            except (
                DeliveryError,
                ControllerException,
                asyncio.TimeoutError,
            ) as d:
                event_data["errors"].append(repr(d))
                continue
            except Exception as e:  # Catch all others
                triesToGo = 0  # Stop loop
                LOGGER.debug("Leave with rejoin exception %s", e)
                event_data["errors"].append(repr(e))

    elif method == 2:
        # Results in rejoin bit 0 on ZNP
        LOGGER.debug("Using Method 2 for Leave")
        res = await u.retry_wrapper(
            src.zdo.request, 0x0034, src.ieee, 0x80, params[p.TRIES]
        )
    elif method == 3:
        # Results in rejoin and leave children bit set on ZNP
        LOGGER.debug("Using Method 3 for Leave")
        res = await u.retry_wrapper(
            src.zdo.request, 0x0034, src.ieee, 0xFF, params[p.TRIES]
        )
    elif method == 4:
        # Results in rejoin and leave children bit set on ZNP
        LOGGER.debug("Using Method 4 for Leave")
        res = await u.retry_wrapper(
            src.zdo.request, 0x0034, src.ieee, 0x83, params[p.TRIES]
        )
    else:
        res = "Not executed, no valid 'method' defined in code"

    event_data["result"] = res
    LOGGER.debug("%s -> %s: leave and rejoin result: %s", src, ieee, res)


async def misc_reinterview(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Re-interview a device without removing it from the network.

    This is the equivalent of the "Reconfigure" button on the ZHA device
    page: zigpy rediscovers the endpoints, clusters and model info, then
    swaps the device in place.  Bindings and attribute reporting are
    re-established by ZHA, which reacts to the `device_reinterviewed`
    event zigpy emits on success.

    Unlike `rejoin`, the device is never asked to leave, so its NWK, its
    entity ids and everything referencing them survive.  Unlike
    `misc_reinitialize`, the existing device is only replaced once
    rediscovery has succeeded: zigpy discovers into a shadow device and
    keeps the old one on failure.

    ieee -- ieee of the device
    """
    if ieee is None:
        msg = f"Provide 'ieee' parameter for {cmd}"
        LOGGER.debug(msg)
        raise ValueError(msg)

    dev = await u.get_device(app, listener, ieee)

    if not hasattr(dev, "reinterview"):
        raise ValueError(
            "Device.reinterview() is not available, zigpy is too old"
        )

    # `reinterview()` does not raise on failure: it logs, emits
    # `device_reinterview_failure` and returns.  It also returns early
    # when a re-interview or an initialization is already running, or
    # while an OTA is in progress.  In every one of those cases the
    # device object is left in place, so comparing identity afterwards is
    # what tells us whether the swap actually happened.  This is the same
    # check ZHA itself uses after calling `async_reinterview_device`.
    await dev.reinterview()

    event_data["result"] = app.devices.get(dev.ieee) is not dev


async def reconfigure(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Reconfigure a device (issue #311).

    Action/automation-callable equivalent of the "Reconfigure" button on
    the ZHA device page: delegates to `misc_reinterview`, which performs
    the same zigpy re-interview the ZHA UI triggers.

    ieee -- ieee of the device
    """
    return await misc_reinterview(
        app, listener, ieee, cmd, data, service, params, event_data
    )


class _PairingEvents:
    """zigpy listener bridging pairing callbacks to HA events."""

    def __init__(self, hass):
        """Store the hass object to fire events on."""
        self._hass = hass
        self.active = False
        self.joined: list[dict] = []

    def device_joined(self, device):
        """A device joined through the open permit window."""
        if not self.active:
            return
        info = {"ieee": str(device.ieee), "nwk": device.nwk}
        if info not in self.joined:
            self.joined.append(info)
        self._hass.bus.async_fire("zha_toolkit_device_joined", info)

    def device_initialized(self, device, *args, **kwargs):
        """A joining device finished its interview."""
        if not self.active:
            return
        info = {"ieee": str(device.ieee), "nwk": device.nwk}
        self._hass.bus.async_fire("zha_toolkit_device_initialized", info)


async def misc_permit(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Open or close the permit-to-join window, with pairing events.

    Fires `zha_toolkit_pairing_started` when the window opens,
    `zha_toolkit_device_joined` for every device joining through it
    and `zha_toolkit_pairing_stopped` when it closes (issue #234).

    Calling the command again while a window is open restarts it: the
    pending stopped event of the previous window is cancelled and the
    join list restarts empty.

    ieee -- optional router to permit joining through
    data -- duration in seconds (default 60, 0 closes the window)
    """
    from homeassistant.helpers.event import async_call_later

    hass = u.get_hass(listener)

    duration = 60 if data in (None, "") else u.str2int(data)
    if not isinstance(duration, int) or duration < 0:
        raise ValueError(f"Invalid duration for {cmd}: {data!r}")
    if duration > 254:
        raise ValueError(f"Maximum duration is 254 seconds for {cmd}")

    state = getattr(app, "zha_toolkit_pairing", None)
    if state is None:
        pairing = _PairingEvents(hass)
        app.add_listener(pairing)
        state = {"timer": None, "listener": pairing}
        app.zha_toolkit_pairing = state
    pairing = state["listener"]
    if state["timer"] is not None:
        # Restarting: cancel the pending stopped event
        state["timer"]()
        state["timer"] = None
    pairing.active = False
    pairing.joined = []

    node = str(ieee) if ieee is not None else None

    if duration == 0:
        # Close the window: the coordinator no longer accepts joins.
        await app.permit(0, node=ieee)
        payload = {"duration": 0, "node": node, "joined": pairing.joined}
        hass.bus.async_fire("zha_toolkit_pairing_stopped", payload)
        event_data["result"] = payload
        return

    await app.permit(duration, node=ieee)
    pairing.active = True

    def _fire_pairing_stopped(now):
        state["timer"] = None
        pairing.active = False
        payload = {
            "duration": duration,
            "node": node,
            "joined": pairing.joined,
        }
        hass.bus.async_fire("zha_toolkit_pairing_stopped", payload)

    state["timer"] = async_call_later(hass, duration, _fire_pairing_stopped)

    payload = {
        "duration": duration,
        "node": node,
        "joined": pairing.joined,
    }
    hass.bus.async_fire("zha_toolkit_pairing_started", payload)
    event_data["result"] = payload


async def misc_settime(
    app, listener, ieee, cmd, data, service, params, event_data
):
    from bisect import bisect
    from datetime import datetime

    import pytz
    from homeassistant.util.dt import DEFAULT_TIME_ZONE, utcnow

    LOGGER.debug(f"Default time zone {DEFAULT_TIME_ZONE}")
    tz = pytz.timezone(str(DEFAULT_TIME_ZONE))

    utc_time = utcnow().astimezone(pytz.UTC).replace(tzinfo=None)
    index = bisect(
        tz._utc_transition_times, utc_time  # type: ignore[union-attr]
    )

    if index is None:
        event_data["success"] = False
        event_data["msg"] = (
            "misc_settime expects DST changes, needs update if None"
        )

    try:
        if (
            tz._utc_transition_times[index]  # type: ignore[union-attr]
            .replace(tzinfo=pytz.UTC)
            .astimezone(tz)
            .dst()
            .total_seconds()
            == 0
        ):
            # First date must be start of dst period
            index = index - 1

        dst1_obj = tz._utc_transition_times[index]  # type: ignore[union-attr]
        dst2_obj = tz._utc_transition_times[  # type: ignore[union-attr]
            index + 1
        ]
        epoch2000 = datetime(2000, 1, 1, tzinfo=None)
        dst1 = (dst1_obj - epoch2000).total_seconds()
        dst2 = (dst2_obj - epoch2000).total_seconds()
        dst1_aware = tz._utc_transition_times[  # type: ignore[union-attr]
            index
        ].replace(tzinfo=pytz.UTC)
        dst2_aware = tz._utc_transition_times[  # type: ignore[union-attr]
            index + 1
        ].replace(tzinfo=pytz.UTC)

        dst1_local = dst1_aware.astimezone(tz)
        dst2_local = dst2_aware.astimezone(tz)

        dst_shift = dst1_local.dst().total_seconds()
        utc_offset = dst2_local.utcoffset().total_seconds()

        LOGGER.debug(
            f"Next dst changes {dst1_obj} .. {dst2_obj}"
            f" EPOCH 2000 {dst1} .. {dst2}"
        )
        LOGGER.debug(
            f"Local {dst1_local} {dst2_local} in {tz}"
            f" {dst1_local.dst().total_seconds()}"
            f" {dst2_local.dst().total_seconds()}"
        )
        LOGGER.debug(f"UTC OFFSET: {utc_offset}  DST OFFSET: {dst_shift}")

        dev = await u.get_device(app, listener, ieee)
        params[p.CLUSTER_ID] = 0x000A  # Time Cluster
        cluster = u.get_cluster_from_params(dev, params, event_data)

        # Prepare read and write lists
        attr_read_list = [
            0,
            1,
            2,
            3,
            4,
            5,
        ]  # Time, Timestatus, Timezone, DstStart, DstEnd, DstShift

        if params[p.READ_BEFORE_WRITE]:
            read_resp = await cluster.read_attributes(attr_read_list)
            event_data["read_before"] = (
                u.dict_to_jsonable(read_resp[0]),
                read_resp[1],
            )
            await u.record_read_data(read_resp, cluster, params, listener)

        EPOCH2000_TIMESTAMP = 946684800
        utctime_towrite = utcnow().timestamp() - EPOCH2000_TIMESTAMP
        attr_write_list = {
            0x0000: utctime_towrite,  # Time
            0x0002: utc_offset,  # Timezone - int32
            0x0003: dst1,  # DstStart - uint32
            0x0004: dst2,  # DstEnd - uint32
            0x0005: dst_shift,  # DstEnd - uint32
        }

        event_data["result_write"] = await cluster.write_attributes(
            attr_write_list
        )

        if params[p.READ_AFTER_WRITE]:
            read_resp = await cluster.read_attributes(attr_read_list)
            event_data["read_after"] = (
                u.dict_to_jsonable(read_resp[0]),
                read_resp[1],
            )
            await u.record_read_data(read_resp, cluster, params, listener)

        event_data["success"] = True
    except DeliveryError as e:
        event_data["success"] = False
        event_data["msg"] = f"{e!r}"


async def misc_energy_scan(
    app, listener, ieee, cmd, data, service, params, event_data
):
    """Run energy scan for each channel."""
    # See https://github.com/zigpy/zigpy-cli/blob/dev/README.md#performing-an-energy-scan  # noqa: E501
    # Lower value means less congestion.

    LOGGER.debug("Energy scan.")
    scan = await app.energy_scan(
        channels=t.Channels.ALL_CHANNELS, duration_exp=4, count=1
    )
    event_data["energy_scan"] = {
        channel: 100 * energy / 255 for channel, energy in scan.items()
    }

    if params[p.CSV_FILE] is not None:
        # write CSV header
        await u.append_to_csvfile(
            ["channel", "energy"],
            "csv",
            params[p.CSV_FILE],
            "Energy Scan",
            listener=listener,
            overwrite=True,
        )
        # write CSV data
        for channel, energy in scan.items():
            await u.append_to_csvfile(
                [channel, 100 * energy / 255],
                "csv",
                params[p.CSV_FILE],
                str(channel),
                listener=listener,
            )
