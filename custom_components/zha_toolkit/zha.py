from __future__ import annotations

import logging
from typing import Any

from . import utils as u
from .params import INTERNAL_PARAMS as p

LOGGER = logging.getLogger(__name__)


def _literal_safe(value: Any) -> Any:
    """Deep-convert *value* to types that survive template re-parsing.

    HA renders ``{{ ... }}`` templates to a string and then applies
    ``ast.literal_eval`` (``Template.async_render(parse_result=True)``),
    so data returned in a service response must only contain plain
    literals (str/int/float/bool/None/list/dict).  ``zha_device_info``
    contains non-literal values such as zigpy's zigbee_signature object
    and the DeviceType enum; their ``str()`` is not a Python literal, so
    ``for_each: "{{ dev_data.devices }}"`` would receive a plain string
    and abort with "must be a list of items" (issue #288).
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _literal_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_literal_safe(v) for v in value]
    return str(value)


async def zha_devices(
    app, listener, ieee, cmd, data, service, params, event_data
):
    doGenerateCSV = params[p.CSV_FILE] is not None

    # Determine fields to render.
    # If the user provides a list, it is also used to
    # limit the contents of "devices" in the event_data.
    if data is not None and isinstance(data, list):
        selectDeviceFields = True
        columns = data
    else:
        selectDeviceFields = False
        columns = [
            "ieee",
            "nwk",
            "manufacturer",
            "model",
            "name",
            "quirk_applied",
            "quirk_class",
            "manufacturer_code",
            "power_source",
            "lqi",
            "rssi",
            "last_seen",
            "available",
            "device_type",
            "user_given_name",
            "device_reg_id",
            "area_id",
        ]
        # TODO: Skipped in columns, needs special handling
        #  'signature'
        #  'endpoints'

    devices = [
        device.zha_device_info for device in listener.device_proxies.values()
    ]

    if ieee is not None:
        ieee = str(ieee)
        # Select only the device with the given address
        devices = [d for d in devices if str(d["ieee"]) == ieee]

    # Set default value for 'devices' in event_data,
    # may be slimmed down.  Ensures that devices is set in case
    # an exception occurs.
    # Normalized to literal-safe types so the response can be re-parsed
    # by HA templates (e.g. for_each) -- the raw 'devices' list above is
    # still used for CSV output below.
    event_data["devices"] = [_literal_safe(d) for d in devices]
    event_data["selectDeviceFields"] = selectDeviceFields

    if params[p.CSV_LABEL] is not None and isinstance(
        params[p.CSV_LABEL], str
    ):
        try:
            # Lambda function gets column and returns False if None
            # This makes compares possible for ints)
            devices = sorted(
                devices,
                key=lambda item: (  # pylint: disable=C3002
                    lambda a: (
                        a is None,
                        str.lower(a) if isinstance(a, str) else a,
                    )
                )(item[params[p.CSV_LABEL]]),
            )
        except Exception:  # nosec
            pass

    if doGenerateCSV or selectDeviceFields:
        if doGenerateCSV:
            # Write CSV header
            await u.append_to_csvfile(
                columns,
                "csv",
                params[p.CSV_FILE],
                "device_dump['HEADER']",
                listener=listener,
                overwrite=True,
            )

        slimmedDevices: list[Any] = []
        for d in devices:
            # Fields for CSV
            csvFields: list[int | str | None] = []
            # Fields for slimmed devices dict
            rawFields: dict[str, Any] = {}

            for c in columns:
                if c not in d.keys():
                    csvFields.append(None)
                else:
                    val = d[c]
                    rawFields[c] = val
                    if c in ["manufacturer", "nwk"] and isinstance(val, int):
                        val = f"0x{val:04X}"

                    csvFields.append(d[c])

            slimmedDevices.append(rawFields)

            if doGenerateCSV:
                LOGGER.debug("Device %r", csvFields)
                await u.append_to_csvfile(
                    csvFields,
                    "csv",
                    params[p.CSV_FILE],
                    f"device_dump[{d['ieee']}]",
                    listener=listener,
                )
        if selectDeviceFields:
            event_data["devices"] = [_literal_safe(d) for d in slimmedDevices]

    if params[p.JSON_OUT] is not None:
        timeStamp = None
        if params[p.JSON_TIMESTAMP] is not None:
            timeStamp = event_data["start_time"].split(".", 1)[0]
        u.write_json_to_file(
            event_data,
            subdir="json",
            fname=params[p.JSON_OUT],
            desc="zha_devices",
            listener=listener,
            normalize_name=False,
            ts=timeStamp,
        )
