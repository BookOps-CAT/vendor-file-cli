import os

import pytest
from click.testing import CliRunner

from vendor_file_cli import main, vendor_file_cli


def test_main(mocker):
    mock_main = mocker.Mock()
    mocker.patch("vendor_file_cli.main", return_value=mock_main)
    with pytest.raises(SystemExit):
        main()


def test_vendor_file_cli():
    runner = CliRunner()
    runner.invoke(vendor_file_cli)
    assert runner.get_default_prog_name(vendor_file_cli) == "vendor-file-cli"


def test_vendor_file_cli_get_all_vendor_files_no_creds(mocker, cli_runner, caplog):
    mocker.patch.dict(os.environ, {}, clear=True)
    cli_runner.invoke(cli=vendor_file_cli, args=["vendor-files", "-v", "eastview"])
    assert (
        "vendor_file_cli",
        10,
        "Vendor credentials not in environment variables. Loading from file.",
    ) in caplog.record_tuples
    assert (
        "vendor_file_cli.utils",
        40,
        "Vendor credentials file not found.",
    ) in caplog.record_tuples


def test_vendor_file_cli_get_recent_vendor_files(cli_runner, caplog):
    cli_runner.invoke(cli=vendor_file_cli, args=["vendor-files", "-v", "eastview"])
    assert "(NSDROP) Connecting to " in caplog.text
    assert "(EASTVIEW) Connecting to " in caplog.text
    assert "(EASTVIEW) Client session closed" in caplog.text
