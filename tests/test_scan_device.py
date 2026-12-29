"""Handler tests for scan_device (FR-5, issue #403).

Covers reading attributes on devices whose endpoint carries a
manufacturer id: the read must not lose a whole chunk when one
attribute id has no zigpy definition for that manufacturer code, and
a same-id manufacturer report is flagged identical_in_manf when
identical, nested under coexists_as_manf when differing. The device
and cluster layers are mocked.
"""

import asyncio
from unittest import mock

from zigpy import types as t
from zigpy.zcl import foundation as f

from custom_components.zha_toolkit import scan_device

MANF = 0x1233


def _record(attrid, status, value=None):
    """Build a ReadAttributeRecord, with a TypeValue on success."""
    type_value = None
    if status == f.Status.SUCCESS:
        type_value = f.TypeValue(type=t.uint8_t(0x20), value=value)
    return f.ReadAttributeRecord(
        attrid=attrid, status=status, value=type_value
    )


def _read_rsp(*records):
    return f.ReadAttributesResponse(status_records=list(records))


def _cluster(read_side_effect):
    """Cluster mock whose classified read_attributes raises KeyError.

    zigpy resolves ids through find_attribute(..., manufacturer_code=),
    which raises KeyError when an id has no definition for the code;
    only read_attributes_raw must be used.
    """
    cluster = mock.Mock()
    cluster.read_attributes = mock.AsyncMock(side_effect=KeyError(MANF))
    cluster.read_attributes_raw = mock.AsyncMock(side_effect=read_side_effect)
    return cluster


def test_read_attr_raw_success_with_manufacturer_code():
    """Values are returned even when read_attributes would raise."""
    cluster = _cluster([_read_rsp(_record(0x0000, f.Status.SUCCESS, value=5))])

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000], manufacturer=MANF)
    )

    assert success == {0x0000: 5}
    assert failed == {}
    cluster.read_attributes.assert_not_called()
    cluster.read_attributes_raw.assert_called_once_with(
        [0x0000], manufacturer=MANF
    )


def test_read_attr_default_response_fails_whole_chunk():
    """A Default Response marks every requested id as failed."""
    cluster = _cluster(
        [
            f.DefaultResponse(
                command_id=0x00, status=f.Status.UNSUPPORTED_ATTRIBUTE
            )
        ]
    )

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000, 0x0001], manufacturer=MANF)
    )

    assert success == {}
    assert failed == {
        0x0000: f.Status.UNSUPPORTED_ATTRIBUTE,
        0x0001: f.Status.UNSUPPORTED_ATTRIBUTE,
    }


def test_read_attr_chunk_insufficient_space_rereads_singly():
    """A chunk-wide INSUFFICIENT_SPACE Default Response re-reads singly."""
    cluster = _cluster(
        [
            f.DefaultResponse(
                command_id=0x00, status=f.Status.INSUFFICIENT_SPACE
            ),
            _read_rsp(_record(0x0000, f.Status.SUCCESS, value=1)),
            _read_rsp(_record(0x0001, f.Status.SUCCESS, value=2)),
        ]
    )

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000, 0x0001], manufacturer=MANF)
    )

    assert success == {0x0000: 1, 0x0001: 2}
    assert failed == {}
    calls = cluster.read_attributes_raw.call_args_list
    assert calls[1].args[0] == [0x0000]
    assert calls[2].args[0] == [0x0001]


def test_read_attr_single_insufficient_space_default_response_fails():
    """A singleton INSUFFICIENT_SPACE Default Response fails, no loop."""
    cluster = _cluster(
        [
            f.DefaultResponse(
                command_id=0x00, status=f.Status.INSUFFICIENT_SPACE
            )
        ]
    )

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000], manufacturer=MANF)
    )

    assert success == {}
    assert failed == {0x0000: f.Status.INSUFFICIENT_SPACE}


def test_read_attr_rereads_insufficient_space_individually():
    """An attribute that did not fit is re-read alone."""
    cluster = _cluster(
        [
            _read_rsp(
                _record(0x0000, f.Status.SUCCESS, value=1),
                _record(0x0001, f.Status.INSUFFICIENT_SPACE),
            ),
            _read_rsp(_record(0x0001, f.Status.SUCCESS, value=2)),
        ]
    )

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000, 0x0001], manufacturer=MANF)
    )

    assert success == {0x0000: 1, 0x0001: 2}
    assert failed == {}
    second_call = cluster.read_attributes_raw.call_args_list[1]
    assert second_call.args[0] == [0x0001]


def test_read_attr_rereads_missing_record_individually():
    """An id omitted from the response is re-read alone."""
    cluster = _cluster(
        [
            _read_rsp(_record(0x0000, f.Status.SUCCESS, value=1)),
            _read_rsp(_record(0x0001, f.Status.UNSUPPORTED_ATTRIBUTE)),
        ]
    )

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000, 0x0001], manufacturer=MANF)
    )

    assert success == {0x0000: 1}
    assert failed == {0x0001: f.Status.UNSUPPORTED_ATTRIBUTE}


def test_read_attr_single_id_without_record_terminates():
    """A single id omitted from the response fails, no infinite loop."""
    cluster = _cluster([_read_rsp()])

    success, failed = asyncio.run(
        scan_device.read_attr(cluster, [0x0000], manufacturer=MANF)
    )

    assert success == {}
    assert failed == {0x0000: f.Status.INSUFFICIENT_SPACE}


def _scan_cluster(cluster, manufacturer, passes):
    """Run scan_cluster with discovery and command scans mocked."""

    async def fake_discover(cl, manf=None, tries=3):
        return dict(passes[manf])

    async def fake_commands(cl, is_server, tries=3):
        return {}

    with (
        mock.patch.object(
            scan_device, "discover_attributes_extended", fake_discover
        ),
        mock.patch.object(
            scan_device, "discover_commands_received", fake_commands
        ),
        mock.patch.object(
            scan_device, "discover_commands_generated", fake_commands
        ),
    ):
        return asyncio.run(
            scan_device.scan_cluster(cluster, manufacturer=manufacturer)
        )


def _cluster_stub():
    cluster = mock.Mock()
    cluster.cluster_id = 0x0000
    cluster.name = "Basic"
    cluster.ep_attribute = "basic"
    return cluster


def test_scan_cluster_records_coexists_as_manf():
    """A differing same-id manf entry is recorded under coexists_as_manf."""
    passes = {
        None: {
            "0x0000": {"attribute_id": "0x0000", "attribute_value": 5},
        },
        MANF: {
            "0x0000": {"attribute_id": "0x0000", "manf_id": MANF},
            "0x0001": {"attribute_id": "0x0001", "manf_id": MANF},
        },
    }

    result = _scan_cluster(_cluster_stub(), MANF, passes)

    attributes = result["attributes"]
    standard = attributes["0x0000"]
    assert standard["attribute_value"] == 5
    assert standard["coexists_as_manf"] == {
        "attribute_id": "0x0000",
        "manf_id": MANF,
    }
    assert "identical_in_manf" not in standard
    # Manf-only id: added at top level, no flag recorded
    assert attributes["0x0001"] == {
        "attribute_id": "0x0001",
        "manf_id": MANF,
    }


def test_scan_cluster_standard_primary_when_manf_has_value():
    """Standard entry stays primary even when the manf pass read a value."""
    passes = {
        None: {
            "0x0000": {"attribute_id": "0x0000"},
        },
        MANF: {
            "0x0000": {
                "attribute_id": "0x0000",
                "manf_id": MANF,
                "attribute_value": 7,
            },
        },
    }

    result = _scan_cluster(_cluster_stub(), MANF, passes)

    standard = result["attributes"]["0x0000"]
    assert "attribute_value" not in standard
    assert standard["coexists_as_manf"]["attribute_value"] == 7
    assert standard["coexists_as_manf"]["manf_id"] == MANF


def _full_entry(value):
    """A complete attribute entry as discover_attributes_extended builds it."""
    return {
        "attribute_id": "0x0000",
        "attribute_name": "zcl_version",
        "value_type": ["0x20", "uint8_t", "uint"],
        "access": "READ",
        "access_acl": 1,
        "attribute_value": value,
    }


def test_scan_cluster_identical_manf_report_sets_flag():
    """An identical manf report flags the standard entry, no nested entry."""
    passes = {
        None: {"0x0000": _full_entry(3)},
        MANF: {"0x0000": {**_full_entry(3), "manf_id": MANF}},
    }

    result = _scan_cluster(_cluster_stub(), MANF, passes)

    standard = result["attributes"]["0x0000"]
    assert standard["identical_in_manf"] == f"0x{MANF:04x}"
    assert "coexists_as_manf" not in standard
    assert standard["attribute_value"] == 3


def test_scan_cluster_differing_value_keeps_coexists():
    """A differing attribute_value counts as different, not identical."""
    passes = {
        None: {"0x0000": _full_entry(3)},
        MANF: {"0x0000": {**_full_entry(4), "manf_id": MANF}},
    }

    result = _scan_cluster(_cluster_stub(), MANF, passes)

    standard = result["attributes"]["0x0000"]
    assert "identical_in_manf" not in standard
    assert standard["coexists_as_manf"]["attribute_value"] == 4
    assert standard["coexists_as_manf"]["manf_id"] == MANF


def test_scan_cluster_empty_bytes_manf_skips_manf_pass():
    """The legacy b"" sentinel is not manf-like: no manf pass, no crash.

    isManf(b"") is False since the root-cause fix, so scan_cluster
    runs a single standard pass and never reaches the hex format.
    """
    passes = {
        None: {"0x0000": _full_entry(3)},
        # No b"" key: a manf pass with the sentinel would KeyError here
    }

    result = _scan_cluster(_cluster_stub(), b"", passes)

    # Single standard pass only: the b"" key was never consulted
    assert result["attributes"] == {"0x0000": _full_entry(3)}


def test_scan_cluster_non_integer_manf_nests_identical_report():
    """A non-integer code that passes isManf nests instead of crashing.

    Pins the defensive isinstance guard: a non-empty string is
    manf-like, so the manf pass runs, but it has no hex format.
    """
    passes = {
        None: {"0x0000": _full_entry(3)},
        "0x1233": {"0x0000": {**_full_entry(3), "manf_id": "0x1233"}},
    }

    result = _scan_cluster(_cluster_stub(), "0x1233", passes)

    standard = result["attributes"]["0x0000"]
    assert "identical_in_manf" not in standard
    assert standard["coexists_as_manf"]["manf_id"] == "0x1233"


def test_discover_attributes_extended_reads_value_with_manf():
    """End-to-end: a discovered readable attribute gets its value."""
    attr_rec = mock.Mock(attrid=0x0000, datatype=0x20, acl=0x01)
    cluster = _cluster([_read_rsp(_record(0x0000, f.Status.SUCCESS, value=5))])
    cluster.attributes = {}
    cluster.discover_attributes_extended = mock.AsyncMock(
        return_value=(True, [attr_rec])
    )

    result = asyncio.run(
        scan_device.discover_attributes_extended(
            cluster, manufacturer=MANF, tries=1
        )
    )

    assert result["0x0000"]["attribute_value"] == 5
    assert result["0x0000"]["manf_id"] == MANF
