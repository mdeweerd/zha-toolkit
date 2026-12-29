from __future__ import annotations

import asyncio
import logging

from zigpy import types as t
from zigpy.exceptions import ControllerException, DeliveryError
from zigpy.zcl import foundation

from . import utils as u
from .params import INTERNAL_PARAMS as p

LOGGER = logging.getLogger(__name__)


ACCESS_CONTROL_MAP = {0x01: "READ", 0x02: "WRITE", 0x04: "REPORT"}


@u.retryable(
    (
        DeliveryError,
        ControllerException,
        asyncio.CancelledError,
        asyncio.TimeoutError,
    ),
    tries=3,
)
async def read_attr(cluster, attrs, manufacturer=None):
    """Read attributes, returning (success, failed) dicts by attribute id.

    cluster.read_attributes() resolves each id through
    Cluster.find_attribute(..., manufacturer_code=...), which raises
    KeyError for the whole chunk when a single id has no definition for
    the manufacturer code. Read raw attribute ids instead, like
    utils.cluster_read_attributes does for attr_read/attr_write.
    """
    if u.is_zigpy_ge("1.2.0"):
        return await _read_attributes_raw(cluster, list(attrs), manufacturer)
    return await cluster.read_attributes(
        attrs, allow_cache=False, manufacturer=manufacturer
    )


async def _read_attributes_raw(cluster, ids, manufacturer=None):
    """Read raw attribute ids, re-reading individually what did not fit."""
    success = {}
    failed = {}
    pending = [ids]
    while pending:
        chunk = pending.pop(0)
        rsp = await cluster.read_attributes_raw(
            chunk, manufacturer=manufacturer
        )
        records = rsp[0] if len(rsp) else None
        if not isinstance(records, list):
            # Default Response: one status for the whole chunk, carried
            # in the second field (the first is the command id)
            status = rsp[1] if len(rsp) > 1 else records
            if (
                status == foundation.Status.INSUFFICIENT_SPACE
                and len(chunk) > 1
            ):
                # The chunk did not fit, read one by one
                pending.extend([attr_id] for attr_id in chunk)
            else:
                failed.update({attr_id: status for attr_id in chunk})
            continue
        seen = set()
        for record in records:
            attr_id = int(record.attrid)
            if record.status == foundation.Status.SUCCESS:
                seen.add(attr_id)
                success[attr_id] = getattr(record.value, "value", None)
            elif (
                record.status != foundation.Status.INSUFFICIENT_SPACE
                or len(chunk) == 1
            ):
                seen.add(attr_id)
                failed[attr_id] = record.status
        missing = [attr_id for attr_id in chunk if attr_id not in seen]
        if len(chunk) > 1:
            # Did not fit in the response, read one by one
            pending.extend([attr_id] for attr_id in missing)
        else:
            failed.update(
                {
                    attr_id: foundation.Status.INSUFFICIENT_SPACE
                    for attr_id in missing
                }
            )
    return success, failed


async def scan_results(device, endpoints=None, manufacturer=None, tries=3):
    """Construct scan results from information available in device"""
    result: dict[str, str | list | None] = {
        "ieee": str(device.ieee),
        "nwk": f"0x{device.nwk:04x}",
    }

    LOGGER.debug("Scanning device 0x{%04x}", device.nwk)

    # Get list of endpoints
    #  None -> all endpoints
    #  List or id -> Provided endpoints
    if endpoints is not None and isinstance(endpoints, int):
        endpoints = [endpoints]

    if (
        endpoints is None
        or not isinstance(endpoints, list)
        or len(endpoints) == 0
    ):
        endpoints = []
        for epid, _ep in device.endpoints.items():
            endpoints.append(epid)

    LOGGER.debug("Endpoints %s", endpoints)

    ep_result = []
    for epid in endpoints:
        if epid == 0:
            continue
        if epid in device.endpoints:
            LOGGER.debug("scanning endpoint #%i", epid)
            ep = device.endpoints[epid]
            result["model"] = ep.model
            result["manufacturer"] = ep.manufacturer
            if u.isManf(ep.manufacturer_id):
                result["manufacturer_id"] = f"0x{ep.manufacturer_id}"
            else:
                result["manufacturer_id"] = None
            endpoint = {
                "id": epid,
                "device_type": f"0x{ep.device_type:04x}",
                "profile": f"0x{ep.profile_id:04x}",
            }
            if epid != 242:
                LOGGER.debug(
                    "Scanning endpoint #%i with manf '%r'", epid, manufacturer
                )
                endpoint.update(
                    await scan_endpoint(ep, manufacturer, tries=tries)
                )
                if not u.isManf(manufacturer) and u.isManf(ep.manufacturer_id):
                    LOGGER.debug(
                        "Scanning endpoint #%i with manf '%r'",
                        epid,
                        ep.manufacturer_id,
                    )
                    endpoint.update(
                        await scan_endpoint(
                            ep, ep.manufacturer_id, tries=tries
                        )
                    )
            ep_result.append(endpoint)

    result["endpoints"] = ep_result
    return result


async def scan_endpoint(ep, manufacturer=None, tries=3):
    result = {}
    clusters = {}
    for cluster in ep.in_clusters.values():
        LOGGER.debug(
            "Scanning input cluster 0x{:04x}/'{}' ".format(
                cluster.cluster_id, cluster.ep_attribute
            )
        )
        key = f"0x{cluster.cluster_id:04x}"
        clusters[key] = await scan_cluster(
            cluster, is_server=True, manufacturer=manufacturer, tries=tries
        )
    result["in_clusters"] = dict(sorted(clusters.items(), key=lambda k: k[0]))

    clusters = {}
    for cluster in ep.out_clusters.values():
        LOGGER.debug(
            "Scanning output cluster 0x{:04x}/'{}'".format(
                cluster.cluster_id, cluster.ep_attribute
            )
        )
        key = f"0x{cluster.cluster_id:04x}"
        clusters[key] = await scan_cluster(
            cluster, is_server=True, manufacturer=manufacturer, tries=tries
        )
    result["out_clusters"] = dict(sorted(clusters.items(), key=lambda k: k[0]))
    return result


async def scan_cluster(cluster, is_server=True, manufacturer=None, tries=3):
    if is_server:
        cmds_gen = "commands_generated"
        cmds_rec = "commands_received"
    else:
        cmds_rec = "commands_generated"
        cmds_gen = "commands_received"
    attributes = await discover_attributes_extended(cluster, None, tries=tries)
    LOGGER.debug("scan_cluster attributes (none): %s", attributes)
    if u.isManf(manufacturer):
        LOGGER.debug(
            "scan_cluster attributes (none) with manf '%s': %s",
            manufacturer,
            attributes,
        )
        manf_attributes = await discover_attributes_extended(
            cluster, manufacturer, tries=tries
        )
        for key, attr in manf_attributes.items():
            existing = attributes.get(key)
            if existing is None:
                attributes[key] = attr
                continue
            # Same attribute id discovered with and without manufacturer
            # code: ZCL 2.6.1.4 allows manufacturer attributes over the
            # full 16-bit range, so both namespaces can define the same
            # id with different types (zigpy/zigpy#872; a zigpy developer
            # calls overriding standard attributes bad practice). Keep
            # the standard entry primary: flag an identical manufacturer
            # report, nest a differing one, rather than mixing value and
            # metadata across namespaces.
            manf_report = {k: v for k, v in attr.items() if k != "manf_id"}
            if manf_report == existing and isinstance(manufacturer, int):
                # Identical report in the manf namespace, valid at the
                # moment of the reading: live values read moments apart
                # in the two passes may differ. Only an integer code
                # has a hex format; the legacy fallback can pass b"",
                # which nests instead of raising TypeError.
                existing["identical_in_manf"] = f"0x{manufacturer:04x}"
            else:
                existing["coexists_as_manf"] = attr

    # LOGGER.debug("scan_cluster attributes: %s", attributes)

    return {
        "cluster_id": f"0x{cluster.cluster_id:04x}",
        "title": cluster.name,
        "name": cluster.ep_attribute,
        "attributes": attributes,
        cmds_rec: await discover_commands_received(
            cluster, is_server, tries=tries
        ),
        cmds_gen: await discover_commands_generated(
            cluster, is_server, tries=tries
        ),
    }


async def discover_attributes_extended(cluster, manufacturer=None, tries=3):
    LOGGER.debug("Discovering attributes extended")
    result = {}
    to_read = []
    attr_id = 0  # Start discovery at attr_id 0
    done = False

    while not done:  # Repeat until all attributes are discovered or timeout
        try:
            done, rsp = await u.retry_wrapper(
                cluster.discover_attributes_extended,
                attr_id,  # Start attribute identifier
                16,  # Number of attributes to discover in this request
                manufacturer=manufacturer,
                tries=tries,
            )
            await asyncio.sleep(0.2)
        except (ValueError, DeliveryError, asyncio.TimeoutError) as ex:
            LOGGER.error(
                (
                    "Failed 'discover_attributes_extended'"
                    " starting 0x%04x/0x%04x."
                    " Error: %s"
                ),
                cluster.cluster_id,
                attr_id,
                ex,
            )
            break
        if isinstance(rsp, foundation.Status):
            LOGGER.error(
                "got %s status for discover_attribute starting 0x%04x/0x%04x",
                rsp,
                cluster.cluster_id,
                attr_id,
            )
            break
        LOGGER.debug("Cluster %s attr_recs: %s", cluster.cluster_id, rsp)
        for attr_rec in rsp:  # Get attribute information from response
            attr_id = attr_rec.attrid
            attr_id = attr_rec.attrid
            attr_def = cluster.attributes.get(
                attr_rec.attrid, (str(attr_rec.attrid), None)
            )
            if u.is_zigpy_ge("0.50.0") and isinstance(
                attr_def, foundation.ZCLAttributeDef
            ):
                attr_name = attr_def.name
            else:
                attr_name = attr_def[0]
            try:
                attr_type = foundation.DataType.from_type_id(attr_rec.datatype)
            except KeyError:
                attr_type = None
            access_acl = t.uint8_t(attr_rec.acl)

            # Note: reading back Array type was fixed in zigpy 0.58.1 .
            if (
                u.is_zigpy_ge("0.58.1") or attr_rec.datatype not in [0x48]
            ) and (access_acl & foundation.AttributeAccessControl.READ != 0):
                to_read.append(attr_id)

            attr_type_hex = f"0x{attr_rec.datatype:02x}"
            if attr_type:
                attr_type_info: str | list[str] = [
                    attr_type_hex,
                    attr_type.python_type.__name__,
                    attr_type.type_class.name,
                ]
            else:
                attr_type_info = attr_type_hex

            if access_acl != 0:
                access = "|".join(
                    [
                        s
                        for x, s in ACCESS_CONTROL_MAP.items()
                        if x & access_acl != 0
                    ]
                )
            else:
                access = "undefined"

            result[attr_id] = {
                "attribute_id": f"0x{attr_id:04x}",
                "attribute_name": attr_name,
                "value_type": attr_type_info,
                "access": access,
                "access_acl": access_acl,
            }
            if u.isManf(manufacturer):
                result[attr_id]["manf_id"] = manufacturer
            attr_id += 1
        await asyncio.sleep(0.2)

    LOGGER.debug("Reading attrs: %s", to_read)
    chunk, to_read = to_read[:4], to_read[4:]
    while chunk:
        try:
            chunk = sorted(chunk)
            success, failed = await read_attr(
                cluster, chunk, manufacturer, tries=tries
            )
            # Failed reads stay at DEBUG: a device legitimately refuses
            # or misses reads (sleeping end devices, ids without a
            # definition under the active manufacturer code), so a
            # higher level would report false errors.
            LOGGER.debug(
                "Reading attr success: %s, failed %s", success, failed
            )
            for attr_id, value in success.items():
                if isinstance(value, bytes):
                    try:
                        value = value.split(b"\x00")[0].decode().strip()
                    except UnicodeDecodeError:
                        value = value.hex()
                    result[attr_id]["attribute_value"] = value
                else:
                    result[attr_id]["attribute_value"] = u.value_to_jsonable(
                        value
                    )
        except (
            DeliveryError,
            asyncio.TimeoutError,
        ) as ex:
            LOGGER.error(
                "Couldn't read 0x%04x/0x%04x: %s",
                cluster.cluster_id,
                attr_id,
                ex,
            )
        except Exception as ex_unexpected:
            LOGGER.error(
                "Unexpected Exception while reading 0x%04x/0x%04x: %s",
                cluster.cluster_id,
                attr_id,
                ex_unexpected,
            )
        chunk, to_read = to_read[:4], to_read[4:]
        await asyncio.sleep(0.2)

    return {f"0x{a_id:04x}": result[a_id] for a_id in sorted(result)}


async def discover_commands_received(
    cluster, is_server, manufacturer=None, tries=3
):
    from zigpy.zcl.foundation import Status

    LOGGER.debug("Discovering commands received")
    # direction = "received" if is_server else "generated"  # noqa: F841
    result = {}
    cmd_id = 0  # Discover commands starting from 0
    done = False

    while not done:
        try:
            done, rsp = await u.retry_wrapper(
                cluster.discover_commands_received,
                cmd_id,  # Start index of commands to discover
                16,  # Number of commands to discover
                manufacturer=manufacturer,
                tries=tries,
            )
            await asyncio.sleep(0.2)
        except (ValueError, DeliveryError, asyncio.TimeoutError) as ex:
            LOGGER.error(
                "Failed to discover 0x%04x commands starting %s. Error: %s",
                cluster.cluster_id,
                cmd_id,
                ex,
            )
            break
        if isinstance(rsp, Status):
            LOGGER.error(
                "got %s status for discover_commands starting %s", rsp, cmd_id
            )
            break
        for cmd_id in rsp:
            cmd_def = cluster.server_commands.get(
                cmd_id, (str(cmd_id), "not_in_zcl", None)
            )
            if isinstance(cmd_def, foundation.ZCLCommandDef):
                cmd_name = cmd_def.name
                schema = cmd_def.schema
            else:
                cmd_name, schema, _ = cmd_def

            cmd_args: str | list[str]
            if isinstance(schema, str):
                cmd_args = schema
            elif isinstance(schema, type) and issubclass(
                schema, foundation.CommandSchema
            ):
                cmd_args = [field.type.__name__ for field in schema.fields]
            else:
                # Unexpected type, get repr to make sure it is ok for json
                cmd_args = f"{schema!r}"

            key = f"0x{cmd_id:02x}"
            result[key] = {
                "command_id": f"0x{cmd_id:02x}",
                "command_name": cmd_name,
                "command_arguments": cmd_args,
            }
            cmd_id += 1
        await asyncio.sleep(0.2)
    return dict(sorted(result.items(), key=lambda k: k[0]))


async def discover_commands_generated(
    cluster, is_server, manufacturer=None, tries=3
):
    from zigpy.zcl.foundation import Status

    LOGGER.debug("Discovering commands generated")
    # direction = "generated" if is_server else "received"  # noqa: F841
    result = {}
    cmd_id = 0  # Initial index of commands to discover
    done = False

    while not done:
        try:
            done, rsp = await u.retry_wrapper(
                cluster.discover_commands_generated,
                cmd_id,  # Start index of commands to discover
                16,  # Number of commands to discover this run
                manufacturer=manufacturer,
                tries=tries,
            )
            await asyncio.sleep(0.2)
        except (ValueError, DeliveryError, asyncio.TimeoutError) as ex:
            LOGGER.error(
                "Failed to discover generated 0x%04X commands"
                " starting %s. Error: %s",
                cluster.cluster_id,
                cmd_id,
                ex,
            )
            break
        if isinstance(rsp, Status):
            LOGGER.error(
                "got %s status for discover_commands starting %s", rsp, cmd_id
            )
            break
        for cmd_id in rsp:
            cmd_def = cluster.client_commands.get(
                cmd_id, (str(cmd_id), "not_in_zcl", None)
            )
            if isinstance(cmd_def, foundation.ZCLCommandDef):
                cmd_name = cmd_def.name
                schema = cmd_def.schema
            else:
                cmd_name, schema, _ = cmd_def

            cmd_args: str | list[str]
            if isinstance(schema, str):
                cmd_args = schema
            elif isinstance(schema, type) and issubclass(
                schema, foundation.CommandSchema
            ):
                cmd_args = [field.type.__name__ for field in schema.fields]
            else:
                # Unexpected type, get repr to make sure it is ok for json
                cmd_args = f"{schema!r}"

            key = f"0x{cmd_id:02x}"
            result[key] = {
                "command_id": f"0x{cmd_id:02x}",
                "command_name": cmd_name,
                "command_args": cmd_args,
            }
            cmd_id += 1
        await asyncio.sleep(0.2)
    return dict(sorted(result.items(), key=lambda k: k[0]))


async def scan_device(
    app, listener, ieee, cmd, data, service, params, event_data
):
    if ieee is None:
        LOGGER.error("missing ieee")
        raise ValueError("missing ieee")

    LOGGER.debug("Running 'scan_device'")

    device = await u.get_device(app, listener, ieee)

    endpoints = params[p.EP_ID]
    manf = params[p.MANF]
    tries = params[p.TRIES]

    if endpoints is None:
        endpoints = []
    elif isinstance(endpoints, int):
        endpoints = [endpoints]
    elif not isinstance(endpoints, list):
        raise ValueError("Endpoint must be int or list of int")

    endpoints = sorted(set(endpoints))  # Uniqify and sort

    scan = await scan_results(
        device, endpoints, manufacturer=manf, tries=tries
    )

    event_data["scan"] = scan

    model = scan.get("model")
    manufacturer = scan.get("manufacturer")

    if len(endpoints) == 0:
        ep_str = ""
    else:
        ep_str = "_" + ("_".join([f"{e:02x}" for e in endpoints]))

    postfix = f"{ep_str}_scan_results.txt"

    # Set a unique filename for each device, using the manf name and
    # the variable part of the device mac address
    if model is not None and u.isManf(manufacturer):
        ieee_tail = "".join([f"{o:02x}" for o in ieee[4::-1]])
        file_name = f"{model}_{manufacturer}_{ieee_tail}{postfix}"
    else:
        ieee_tail = "".join([f"{o:02x}" for o in ieee[::-1]])
        file_name = f"{ieee_tail}{postfix}"

    u.write_json_to_file(
        scan,
        subdir="scans",
        fname=file_name,
        desc="scan results",
        listener=listener,
        normalize_name=True,
    )
