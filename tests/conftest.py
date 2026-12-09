import datetime
import ftplib
import os

import paramiko
import pytest
from click.testing import CliRunner
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
from paramiko import SSHClient
from pymarc import Field, Indicators, Record, Subfield


@pytest.fixture(autouse=True)
def set_caplog_level(caplog):
    caplog.set_level("DEBUG")


def stub_marc() -> Record:
    bib = Record()
    bib.leader = "00454cam a22001575i 4500"
    bib.add_field(Field(tag="001", data="on1381158740"))
    bib.add_field(
        Field(
            tag="852",
            indicators=Indicators("8", " "),
            subfields=[Subfield("h", "ReCAP 23-100000")],
        )
    )
    return bib


@pytest.fixture
def stub_record() -> Record:
    return stub_marc()


class FakeUtcNow(datetime.datetime):
    @classmethod
    def now(cls, tz=datetime.UTC):
        return cls(2024, 6, 1, 1, 0, 0, 0, datetime.UTC)


class MockStatData:
    """Properties for a mock file object."""

    def __init__(self):
        self.filename = "foo.mrc"
        self.st_mtime = 1704070800
        self.st_mode = 33188
        self.st_atime = None
        self.st_gid = 0
        self.st_uid = 0
        self.st_size = 140401


class MockFTP:
    """Mock response from FTP server for a successful login"""

    def __init__(self, *args, **kwargs):
        self.connection = "foo"

    def close(self, *args, **kwargs) -> None:
        self.connection = None

    def connect(self, *args, **kwargs) -> None:
        pass

    def login(self, *args, **kwargs) -> None:
        pass

    def mlsd(self, *args, **kwargs) -> tuple:
        raise ftplib.error_perm

    def nlst(self, *args, **kwargs) -> list[str]:
        return ["foo.mrc"]

    def retrbinary(self, *args, **kwargs) -> bytes:
        file = stub_marc().as_marc21()
        return args[1](file)

    def size(self, *args, **kwargs) -> int:
        return 140401

    def voidcmd(self, *args, **kwargs) -> str:
        return "213 20240101010000"


class MockSFTPClient:
    def __init__(self, *args, **kwargs):
        self.connection = "foo"

    def close(self, *args, **kwargs):
        self.connection = None

    def getfo(self, *args, **kwargs):
        return stub_marc().as_marc21()

    def listdir(self, dir, *args, **kwargs):
        if "NSDROP" in dir:
            return ["bar.mrc"]
        else:
            return ["foo.mrc"]

    def listdir_attr(self, *args, **kwargs):
        return [MockStatData()]

    def putfo(self, *args, **kwargs):
        pass


@pytest.fixture
def stub_client(monkeypatch, mock_sheet_service):
    def stub_response(*args, **kwargs):
        pass

    monkeypatch.setattr("ftplib.FTP.connect", stub_response)
    monkeypatch.setattr("ftplib.FTP.login", stub_response)
    monkeypatch.setattr("paramiko.SSHClient.connect", stub_response)
    monkeypatch.setattr("paramiko.SSHClient.load_system_host_keys", stub_response)
    monkeypatch.setattr("paramiko.SSHClient.set_missing_host_key_policy", stub_response)
    monkeypatch.setattr(SSHClient, "open_sftp", MockSFTPClient)
    monkeypatch.setattr(datetime, "datetime", FakeUtcNow)
    monkeypatch.setattr(ftplib, "FTP", MockFTP)
    monkeypatch.setattr("vendor_file_cli.validator.write_data_to_sheet", stub_response)
    monkeypatch.setattr(os.path, "isfile", lambda *args, **kwargs: True)


@pytest.fixture
def stub_client_mlsd(monkeypatch, stub_client):
    def stub_response(*args, **kwargs):
        return [
            (
                "foo.mrc",
                {
                    "size": 140401,
                    "type": "file",
                    "modify": 1704070800,
                    "unix.mode": "0644",
                },
            )
        ]

    monkeypatch.setattr(MockFTP, "mlsd", stub_response)


@pytest.fixture
def stub_client_auth_error(monkeypatch, stub_client):
    def mock_error_perm(*args, **kwargs):
        raise ftplib.error_perm

    def mock_ssh_error(*args, **kwargs):
        raise paramiko.SSHException

    monkeypatch.setattr("ftplib.FTP.login", mock_error_perm)
    monkeypatch.setattr("paramiko.SSHClient.connect", mock_ssh_error)


@pytest.fixture
def mock_open_file(mocker) -> None:
    vendors = ["NSDROP", "EASTVIEW", "LEILA", "MIDWEST_NYPL", "BAKERTAYLOR_BPL"]
    env = {}
    for vendor in vendors:
        env[f"{vendor}_HOST"] = f"ftp.{vendor.lower()}.com"
        env[f"{vendor}_USER"] = f"{vendor.lower()}"
        env[f"{vendor}_PASSWORD"] = "bar"
        env[f"{vendor}_PORT"] = "21"
        env[f"{vendor}_SRC"] = f"{vendor.lower()}_src"
        env[f"{vendor}_DST"] = f"NSDROP/vendor_records/{vendor.lower()}"
    env["NSDROP_PORT"] = "22"
    env["EASTVIEW_PORT"] = "22"
    for k, v in env.items():
        os.environ[k] = v
    mock_yaml = mocker.Mock(return_value=env)
    mocker.patch("vendor_file_cli.utils.yaml.safe_load", mock_yaml)
    m = mocker.mock_open()
    mocker.patch("vendor_file_cli.utils.open", m)
    mocker.patch.dict(os.environ, {"USERPROFILE": "test"})
    mocker.patch("os.path.exists", lambda *args, **kwargs: True)


@pytest.fixture
def cli_runner(monkeypatch, stub_client) -> CliRunner:
    runner = CliRunner()
    monkeypatch.setattr("logging.config.dictConfig", lambda *args, **kwargs: None)
    return runner


class MockCreds:
    def __init__(self):
        self.token = "foo"
        self.refresh_token = "bar"

    @property
    def valid(self):
        return True

    @property
    def expired(self):
        return False

    def refresh(self, *args, **kwargs):
        self.expired = False
        self.valid = True

    def to_json(self, *args, **kwargs):
        pass

    def run_local_server(self, *args, **kwargs):
        return self


@pytest.fixture
def mock_sheet_config(monkeypatch) -> None:
    def mock_creds(*args, **kwargs):
        return MockCreds()

    monkeypatch.setattr(Credentials, "from_authorized_user_info", mock_creds)


@pytest.fixture
def mock_sheet_service(mocker, mock_sheet_config, mock_open_file) -> None:
    mock = mocker.Mock()
    mocker.patch("googleapiclient.discovery.build", mock)
    mocker.patch("googleapiclient.discovery.build_from_document", mock)
    mocker.patch("vendor_file_cli.utils.configure_sheet", mock)


@pytest.fixture
def mock_sheet_config_expired_creds(monkeypatch, mock_sheet_config):
    monkeypatch.setattr(MockCreds, "valid", False)
    monkeypatch.setattr(MockCreds, "expired", True)


@pytest.fixture
def mock_sheet_config_no_creds(monkeypatch, mock_sheet_config):
    def mock_creds(*args, **kwargs):
        return MockCreds()

    def null_return(*args, **kwargs):
        pass

    monkeypatch.setattr(InstalledAppFlow, "from_client_config", mock_creds)
    monkeypatch.setattr(Credentials, "from_authorized_user_info", null_return)


@pytest.fixture
def mock_sheet_timeout_error(monkeypatch):
    def mock_error(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr("googleapiclient.discovery.build", mock_error)
    monkeypatch.setattr("googleapiclient.discovery.build_from_document", mock_error)


@pytest.fixture
def mock_sheet_auth_error(monkeypatch):
    def mock_error(*args, **kwargs):
        raise ValueError

    monkeypatch.setattr("googleapiclient.discovery.build", mock_error)
    monkeypatch.setattr("googleapiclient.discovery.build_from_document", mock_error)
