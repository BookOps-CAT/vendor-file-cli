import datetime

import pytest

from vendor_file_cli.client import Client
from vendor_file_cli.retriever import get_single_file, get_vendor_file_list


@pytest.mark.parametrize("vendor", ["midwest_nypl", "bakertaylor_bpl"])
def test_get_single_file_no_validation(stub_client, vendor, caplog):
    vendor_client = Client(
        name=vendor, host="ftp.baz.qux", port=21, username="baz", password="qux"
    )
    nsdrop_client = Client(
        name="nsdrop", host="sftp.foo.bar", port=22, username="foo", password="bar"
    )
    get_single_file(
        vendor=vendor,
        file="foo.mrc",
        vendor_client=vendor_client,
        nsdrop_client=nsdrop_client,
        test=True,
    )
    assert f"({vendor.upper()}) Connecting to ftp.baz.qux" in caplog.text
    assert "(NSDROP) Connecting to sftp.foo.bar" in caplog.text
    assert f"(NSDROP) Validating {vendor} file: foo.mrc" not in caplog.text
    assert (
        f"(NSDROP) Writing foo.mrc to `NSDROP/vendor_records/{vendor}`" in caplog.text
    )


def test_get_single_file_with_validation(stub_client, caplog):
    vendor_client = Client(
        name="eastview", host="ftp.baz.qux", port=21, username="baz", password="qux"
    )
    nsdrop_client = Client(
        name="nsdrop", host="sftp.foo.bar", port=22, username="foo", password="bar"
    )
    get_single_file(
        vendor="eastview",
        file="foo.mrc",
        vendor_client=vendor_client,
        nsdrop_client=nsdrop_client,
        test=True,
    )
    assert "(EASTVIEW) Connecting to ftp.baz.qux" in caplog.text
    assert "(NSDROP) Connecting to sftp.foo.bar" in caplog.text
    assert "(NSDROP) Validating eastview file: foo.mrc" in caplog.text
    assert "(NSDROP) Writing foo.mrc to `NSDROP/vendor_records/eastview`" in caplog.text


@pytest.mark.parametrize("vendor", ["midwest_nypl", "bakertaylor_bpl"])
def test_get_vendor_file_list(stub_client, vendor, caplog):
    file_list = []
    with (
        Client(
            name="nsdrop", host="sftp.foo.bar", port=22, username="foo", password="bar"
        ) as nsdrop_client,
        Client(
            name=vendor, host="ftp.baz.qux", port=21, username="baz", password="qux"
        ) as vendor_client,
    ):
        file_list.extend(
            get_vendor_file_list(
                vendor=vendor,
                timedelta=datetime.timedelta(days=1),
                nsdrop_client=nsdrop_client,
                vendor_client=vendor_client,
            )
        )
    assert len(file_list) == 0
    assert "(NSDROP) Connecting to sftp.foo.bar" in caplog.text
    assert f"({vendor.upper()}) Connecting to ftp.baz.qux" in caplog.text
    assert f"({vendor.upper()}) Client session closed" in caplog.text
    assert "(NSDROP) Client session closed" in caplog.text
