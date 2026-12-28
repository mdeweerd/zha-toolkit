"""Handler tests for the attribute services (FR-3).

Covers attr_read, attr_write, conf_report and conf_report_read
without zigbee radio interaction: the device and cluster layers are
mocked.
"""

import asyncio
from unittest import mock

import pytest
from zigpy.typing import UNDEFINED
from zigpy.zcl import foundation as f
from zigpy.zcl.clusters.general import Basic

from custom_components.zha_toolkit import zcl_attr
from custom_components.zha_toolkit.params import INTERNAL_PARAMS as p

IEEE = "00:0d:6f:00:05:7d:2d:34"
ATTR_ID = 5
ATTR_DEF = Basic.attributes_by_name["zcl_version"]


async def fake_get_device(app, listener, ieee):
    return mock.Mock()


def _params(**extra):
    """Default handler parameters for the attribute services."""
    params = {
        p.ATTR_ID: ATTR_ID,
        p.ATTR_TYPE: None,
        p.ATTR_VAL: None,
        p.CLUSTER_ID: 6,
        p.EP_ID: None,
        p.DIR: 0,
        p.MANF: None,
        p.TRIES: 1,
        p.EXPECT_REPLY: True,
        p.READ_BEFORE_WRITE: True,
        p.READ_AFTER_WRITE: False,
        p.WRITE_IF_EQUAL: False,
        p.USE_CACHE: 0,
        p.STATE_ID: None,
        p.STATE_ATTR: None,
        p.ALLOW_CREATE: False,
        p.STATE_VALUE_TEMPLATE: None,
        p.CSV_FILE: None,
        p.CSV_LABEL: None,
        p.MIN_INTERVAL: 1,
        p.MAX_INTERVAL: 10,
        p.REPORTABLE_CHANGE: 0,
    }
    params.update(extra)
    return params


def _run(handler, cmd, params, event_data, cluster):
    """Run an attribute handler with the device layer mocked."""
    with (
        mock.patch.object(zcl_attr.u, "get_device", fake_get_device),
        mock.patch.object(
            zcl_attr.u, "get_cluster_from_params", lambda d, prm, ev: cluster
        ),
    ):
        asyncio.run(
            handler(
                mock.Mock(), None, IEEE, cmd, None, None, params, event_data
            )
        )
    return event_data


def test_attr_read_handler():
    """attr_read reads the attribute and reports success."""
    attr_result = mock.Mock()
    attr_result.attrid = ATTR_ID
    attr_result.value = mock.Mock(type=0x20, value=5)

    async def fake_read(cluster, attrs, manufacturer=None, tries=None):
        assert list(attrs) == [ATTR_ID]
        return ([attr_result], [])

    event_data: dict = {}
    cluster = mock.Mock()

    with (
        mock.patch.object(zcl_attr.u, "get_attr_id", lambda cl, ref: ATTR_ID),
        mock.patch.object(zcl_attr.u, "cluster_read_attributes", fake_read),
    ):
        _run(
            zcl_attr.attr_read,
            zcl_attr.S.ATTR_READ,
            _params(),
            event_data,
            cluster,
        )

    assert event_data["success"] is True
    result_read = event_data["result_read"]
    assert len(result_read[1]) == 0
    assert list(result_read[0].values()) == [5]


def test_attr_read_unknown_attribute_raises():
    """attr_read fails when the attribute id is not determinable."""
    event_data: dict = {"errors": []}

    with mock.patch.object(zcl_attr.u, "get_attr_id", lambda cl, ref: None):
        with pytest.raises(ValueError, match="Could not determine"):
            _run(
                zcl_attr.attr_read,
                zcl_attr.S.ATTR_READ,
                _params(),
                event_data,
                mock.Mock(),
            )

    assert len(event_data["errors"]) == 1


def test_attr_write_handler():
    """attr_write encodes, writes and reports the write status."""

    async def fake_write(
        cluster, attrs, manufacturer=None, tries=None, expect_reply=True
    ):
        assert len(attrs) == 1
        status = mock.Mock(status=f.Status.SUCCESS)
        return [[status]]

    event_data: dict = {}
    params = _params(
        **{
            p.ATTR_TYPE: 0x20,
            p.ATTR_VAL: "5",
            p.READ_BEFORE_WRITE: False,
        }
    )

    with (
        mock.patch.object(zcl_attr.u, "get_attr_id", lambda cl, ref: ATTR_ID),
        mock.patch.object(
            zcl_attr.u, "attr_encode", lambda val, type_: (5, None, 5)
        ),
        mock.patch.object(zcl_attr.u, "cluster__write_attributes", fake_write),
    ):
        _run(
            zcl_attr.attr_write,
            "attr_write",
            params,
            event_data,
            mock.Mock(),
        )

    assert event_data["success"] is True
    assert event_data["attr_type"] == "0x20"
    assert event_data["compare_val"] == 5
    assert "result_write" in event_data


def test_attr_write_handler_expect_reply_false():
    """attr_write passes expect_reply=False through to the write call."""
    captured = {}

    async def fake_write(
        cluster, attrs, manufacturer=None, tries=None, expect_reply=True
    ):
        captured["expect_reply"] = expect_reply
        assert len(attrs) == 1
        status = mock.Mock(status=f.Status.SUCCESS)
        return [[status]]

    event_data: dict = {}
    params = _params(
        **{
            p.ATTR_TYPE: 0x20,
            p.ATTR_VAL: "5",
            p.READ_BEFORE_WRITE: False,
            p.EXPECT_REPLY: False,
        }
    )

    with (
        mock.patch.object(zcl_attr.u, "get_attr_id", lambda cl, ref: ATTR_ID),
        mock.patch.object(
            zcl_attr.u, "attr_encode", lambda val, type_: (5, None, 5)
        ),
        mock.patch.object(zcl_attr.u, "cluster__write_attributes", fake_write),
    ):
        _run(
            zcl_attr.attr_write,
            "attr_write",
            params,
            event_data,
            mock.Mock(),
        )

    assert event_data["success"] is True
    assert captured["expect_reply"] is False


def test_conf_report_handler_success():
    """conf_report configures reporting through the zigpy >= 0.91 API."""
    cluster = mock.MagicMock()
    cluster.find_attribute = mock.Mock(return_value=ATTR_DEF)
    cluster.configure_reporting = mock.AsyncMock(
        return_value={ATTR_DEF: f.Status.SUCCESS}
    )

    event_data: dict = {}

    _run(
        zcl_attr.conf_report,
        "conf_report",
        _params(**{p.ATTR_ID: 0}),
        event_data,
        cluster,
    )

    cluster.find_attribute.assert_called_once_with(
        0, manufacturer_code=UNDEFINED
    )
    cluster.configure_reporting.assert_awaited_once_with(ATTR_DEF, 1, 10, 0)
    assert event_data["success"] is True
    assert event_data["result_conf"] == [
        {
            "status": 0,
            "status_name": "SUCCESS",
            "attribute_id": 0,
            "attribute_name": "zcl_version",
        }
    ]


def test_conf_report_handler_failure_status():
    """conf_report reports failure for an unsupported attribute."""
    cluster = mock.MagicMock()
    cluster.find_attribute = mock.Mock(return_value=ATTR_DEF)
    cluster.configure_reporting = mock.AsyncMock(
        return_value={ATTR_DEF: f.Status.UNSUPPORTED_ATTRIBUTE}
    )

    event_data: dict = {}

    _run(
        zcl_attr.conf_report,
        "conf_report",
        _params(**{p.ATTR_ID: 0}),
        event_data,
        cluster,
    )

    assert event_data["success"] is False
    status_name = event_data["result_conf"][0]["status_name"]
    assert status_name == "UNSUPPORTED_ATTRIBUTE"


def test_conf_report_read_handler():
    """conf_report_read serializes the report configuration read."""
    rcfg = mock.Mock()
    rcfg.attrid = ATTR_ID
    rcfg.direction = 0
    rcfg.datatype = 0x20
    rcfg.min_interval = 1
    rcfg.max_interval = 10
    rcfg.reportable_change = None

    cfg_with_status = mock.Mock()
    cfg_with_status.status = f.Status.SUCCESS
    cfg_with_status.config = rcfg

    result = mock.Mock()
    result.attribute_configs = [cfg_with_status]

    cluster = mock.MagicMock()
    cluster.name = "on_off"
    cluster.cluster_id = 6
    cluster.endpoint.endpoint_id = 1
    cluster.attributes = {ATTR_ID: ATTR_DEF}
    cluster.my_read_reporting_configuration_multiple = mock.AsyncMock(
        return_value=result
    )

    event_data: dict = {}

    _run(
        zcl_attr.conf_report_read,
        "conf_report_read",
        _params(),
        event_data,
        cluster,
    )

    cluster.my_read_reporting_configuration_multiple.assert_awaited_once_with(
        [ATTR_ID], manufacturer=None
    )
    assert event_data["success"] is True
    rows = event_data["result_conf"]
    assert len(rows) == 1
    assert rows[0]["cluster"] == "on_off"
    assert rows[0]["cluster_id"] == "0x0006"
    assert rows[0]["ep"] == 1
    assert rows[0]["attr_id"] == "0x0005"
    assert rows[0]["attr"] == "zcl_version"
    assert rows[0]["type"] == "0x20"
    assert rows[0]["min_interval"] == (1,)
