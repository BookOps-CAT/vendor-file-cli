from vendor_file_cli.commands import get_vendor_files


def test_get_vendor_files(stub_client, caplog):
    get_vendor_files(vendor="leila", days=300)
    assert "(NSDROP) Connecting to " in caplog.text
    assert "(LEILA) Connecting to " in caplog.text
    assert "(LEILA) 1 file(s) on LEILA server to copy to NSDROP" in caplog.text
    assert "(NSDROP) Writing foo.mrc to `NSDROP/vendor_records/leila`" in caplog.text
    assert "(NSDROP) 1 file(s) copied to `NSDROP/vendor_records/leila`" in caplog.text
    assert "(LEILA) Client session closed" in caplog.text
    assert "(NSDROP) Client session closed" in caplog.text


def test_get_vendor_files_no_files(stub_client, caplog):
    get_vendor_files(vendor="eastview", days=1, hours=1)
    assert "(NSDROP) Connecting to ftp.nsdrop.com via SFTP client" in caplog.text
    assert "(EASTVIEW) Connecting to ftp.eastview.com via SFTP client" in caplog.text
    assert "(EASTVIEW) 0 file(s) on EASTVIEW server to copy to NSDROP" in caplog.text
    assert "(EASTVIEW) Client session closed" in caplog.text
    assert "(NSDROP) Client session closed" in caplog.text
