import logging
from typing import Any

from . import utils as u
from .params import INTERNAL_PARAMS as p
from .params import USER_PARAMS as P

LOGGER = logging.getLogger(__name__)


ERR003_PARAMETER_MISSING = "Expecting parameter '{}'"
ERR004_NOT_IN_CLUSTER = "In cluster 0x%04X not found for '%s', endpoint %s"
ERR005_NOT_OUT_CLUSTER = "Out cluster 0x%04X not found for '%s', endpoint %s"


async def zcl_cmd(app, listener, ieee, cmd, data, service, params, event_data):
    from zigpy import types as t
    from zigpy.zcl import foundation

    # Group support (issue #281): the optional 'group' parameter
    # targets a zigbee group instead of a single device.
    group_ref = None
    if service is not None:
        group_ref = service.data.get(P.GROUP)

    if group_ref is not None:
        if ieee is not None:
            msg = "Provide either 'ieee' or 'group', not both"
            LOGGER.error(msg)
            raise ValueError(msg)

        group = u.get_group(app, listener, group_ref)
        event_data["group"] = {
            "group_id": int(group.group_id),
            "name": group.name,
        }
        await zcl_cmd_group(group, params, event_data)
        return

    # Verify parameter presence

    if ieee is None:
        msg = ERR003_PARAMETER_MISSING.format("ieee")
        LOGGER.error(msg)
        raise ValueError(msg)

    dev = await u.get_device(app, listener, ieee)
    # The next line will also update the endpoint if it is not set
    cluster = u.get_cluster_from_params(dev, params, event_data)

    # Extract parameters

    # Endpoint to send command to
    ep_id = params[p.EP_ID]
    # Cluster to send command to
    cluster_id = params[p.CLUSTER_ID]
    # The command to send
    cmd_id = params[p.CMD_ID]
    if cmd_id is None:
        raise ValueError(ERR003_PARAMETER_MISSING, P.CMD)

    # The direction (to in or out cluster)
    dir_int = params[p.DIR]

    # Get manufacturer
    manf = params[p.MANF]

    # Get tries
    tries = params[p.TRIES]

    # Get expect_reply
    expect_reply = params[p.EXPECT_REPLY]

    cmd_args = params[p.ARGS]
    kw_args = params[p.KWARGS]

    # Direction 0 = Client to Server, as in protocol bit
    is_in_cluster = dir_int == 0

    if ep_id not in dev.endpoints:
        msg = f"Endpoint {ep_id} not found for '{repr(ieee)}'"
        LOGGER.error(msg)
        raise ValueError(msg)

    endpoint = dev.endpoints[ep_id]

    org_cluster_cmd_defs = {}

    # Exception caught in the try/catch below to throw after
    #   restoring cluster definitions
    caught_e = None

    try:
        if is_in_cluster:
            if cluster_id not in endpoint.in_clusters:
                msg = ERR004_NOT_IN_CLUSTER.format(
                    cluster_id, repr(ieee), ep_id
                )
                LOGGER.error(msg)
                raise ValueError(msg)

            # Cluster is found
            cluster = endpoint.in_clusters[cluster_id]

            # Change command specification ourselves ...

            if (cluster_id == 5) and (cmd_id == 0):
                org_cluster_cmd_defs[0] = cluster.server_commands[0]
                cluster.server_commands[0] = (
                    "add",
                    (
                        t.uint16_t,
                        t.uint8_t,
                        t.uint16_t,
                        t.CharacterString,
                        t.Optional(t.List[t.uint8_t]),
                    ),
                    False,
                )
            elif cmd_id not in cluster.server_commands:
                schema_dict: dict[str, Any] = {}

                if cmd_args is not None:
                    schema_dict = {
                        f"param{i + 1}": t.uint8_t
                        for i in range(len(cmd_args))
                    }

                temp = foundation.ZCLCommandDef(
                    # dict schemas are compiled by with_compiled_schema() below
                    schema=schema_dict,  # type: ignore[arg-type]
                    direction=foundation.Direction.Client_to_Server,
                    id=cmd_id,
                    name="schema",
                )
                cmd_schema = temp.with_compiled_schema().schema
                cmd_def = foundation.ZCLCommandDef(
                    name=f"zha_toolkit_dummy_cmd{cmd_id}",
                    id=cmd_id,
                    schema=cmd_schema,
                    direction=foundation.Direction.Client_to_Server,
                    is_manufacturer_specific=(manf is not None),
                )

                org_cluster_cmd_defs[cmd_id] = None
                cluster.server_commands[cmd_id] = cmd_def

            event_data["cmd_reply"] = await u.retry_wrapper(
                cluster.command,
                cmd_id,
                *cmd_args,
                manufacturer=manf,
                expect_reply=expect_reply,
                tries=tries,
                **kw_args,
            )
        else:
            if cluster_id not in endpoint.out_clusters:
                msg = ERR005_NOT_OUT_CLUSTER.format(
                    cluster_id, repr(ieee), ep_id
                )
                LOGGER.error(msg)
                raise ValueError(msg)

            # Found cluster
            cluster = endpoint.out_clusters[cluster_id]

            # Note: client_command not tested
            event_data["cmd_reply"] = await cluster.client_command(
                cmd_id, *cmd_args, manufacturer=manf, **kw_args
            )
    except Exception as e:
        caught_e = e
    finally:
        # Restore replaced cluster command definitions
        # LOGGER.debug("replaced %s", org_cluster_cmd_defs)
        for key, cmd_def in org_cluster_cmd_defs.items():
            if is_in_cluster:
                if cmd_def is not None:
                    cluster.server_commands[key] = cmd_def
                else:
                    del cluster.server_commands[key]

            else:
                if cmd_def is not None:
                    cluster.client_commands[key] = cmd_def
                else:
                    del cluster.client_commands[key]
        if caught_e is not None:
            raise caught_e

    # Could check cluster.client_command, cluster_server commands


async def zcl_cmd_group(group, params, event_data):
    """Send the command to all members of a zigbee group."""
    from zigpy import types as t
    from zigpy.group import GroupCluster
    from zigpy.zcl import foundation

    # Cluster to send command to
    cluster_id = params[p.CLUSTER_ID]
    if not isinstance(cluster_id, int):
        msg = f"Cluster must be numeric {cluster_id}"
        LOGGER.error(msg)
        raise ValueError(msg)

    # The command to send
    cmd_id = params[p.CMD_ID]
    if cmd_id is None:
        raise ValueError(ERR003_PARAMETER_MISSING, P.CMD)

    # Get manufacturer
    manf = params[p.MANF]

    # Get tries
    tries = params[p.TRIES]

    # Get expect_reply
    expect_reply = params[p.EXPECT_REPLY]

    cmd_args = params[p.ARGS]
    kw_args = params[p.KWARGS]

    # A group has one virtual endpoint, as in HA core's group command
    # service: there is no endpoint id, the group is addressed with
    # multicast.
    try:
        cluster = group.endpoint[cluster_id]
    except KeyError:
        # zigpy only instantiates registered clusters: use a bare
        # group cluster for manufacturer-specific cluster ids.
        cluster = GroupCluster(group.endpoint, is_server=True)
        cluster.cluster_id = t.uint16_t(cluster_id)

    org_cluster_cmd_defs: dict[int, Any] = {}

    # Exception caught in the try/catch below to throw after
    #   restoring cluster definitions
    caught_e = None

    try:
        if cmd_id not in cluster.server_commands:
            schema_dict: dict[str, Any] = {}

            if cmd_args is not None:
                schema_dict = {
                    f"param{i + 1}": t.uint8_t for i in range(len(cmd_args))
                }

            temp = foundation.ZCLCommandDef(
                # dict schemas are compiled by with_compiled_schema() below
                schema=schema_dict,  # type: ignore[arg-type]
                direction=foundation.Direction.Client_to_Server,
                id=cmd_id,
                name="schema",
            )
            cmd_schema = temp.with_compiled_schema().schema
            cmd_def = foundation.ZCLCommandDef(
                name=f"zha_toolkit_dummy_cmd{cmd_id}",
                id=cmd_id,
                schema=cmd_schema,
                direction=foundation.Direction.Client_to_Server,
                is_manufacturer_specific=(manf is not None),
            )

            org_cluster_cmd_defs[cmd_id] = None
            cluster.server_commands[cmd_id] = cmd_def

        event_data["cmd_reply"] = await u.retry_wrapper(
            cluster.command,
            cmd_id,
            *cmd_args,
            manufacturer=manf,
            expect_reply=expect_reply,
            tries=tries,
            **kw_args,
        )
    except Exception as e:
        caught_e = e
    finally:
        # Restore replaced cluster command definitions
        for key, cmd_def in org_cluster_cmd_defs.items():
            if cmd_def is not None:
                cluster.server_commands[key] = cmd_def
            else:
                del cluster.server_commands[key]
        if caught_e is not None:
            raise caught_e
