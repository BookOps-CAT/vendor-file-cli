import io

import pytest

from vendor_file_cli.client import Client


class TestClient:
    """Test the ftpClient class with mock responses."""

    @pytest.mark.parametrize("port", [21, 22])
    def test_client(self, stub_client, port, caplog):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=port,
        ) as client:
            assert client.session.connection is not None
        assert "(TEST) Connecting to ftp.testvendor.com" in caplog.text
        assert "(TEST) Client session closed" in caplog.text

    def test_client_invalid_port(self, stub_client):
        with pytest.raises(ValueError) as exc:
            Client(
                host="ftp.testvendor.com",
                name="test",
                username="test_username",
                password="*****",
                port=23,
            )
        assert str(exc.value) == "Cannot connect to server. Invalid port value: 23"

    @pytest.mark.parametrize("port", [21, 22])
    def test_client_auth_error(self, stub_client_auth_error, port):
        with pytest.raises(ConnectionError) as exc:
            Client(
                host="ftp.testvendor.com",
                name="test",
                username="test_username",
                password="*****",
                port=port,
            )
        assert str(exc.value) == "Unable to connect to ftp.testvendor.com: "

    @pytest.mark.parametrize("port", [21, 22])
    def test_client_get_file(self, stub_client, port):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=port,
        ) as client:
            file = client.get_file(dir="bar", file="foo.mrc")
        assert file.read() == b""

    @pytest.mark.parametrize("port", [21, 22])
    def test_client_list_file_info(self, stub_client, port):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=port,
        ) as client:
            file_list = client.list_file_info(dir="bar")
        assert len(file_list) > 0
        assert file_list[0]["file_name"] == "foo.mrc"

    def test_client_list_file_info_ftp_mlsd(self, stub_client_mlsd):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=21,
        ) as client:
            file_list = client.list_file_info("dir")
        assert len(file_list) > 0
        assert file_list[0]["file_name"] == "foo.mrc"

    @pytest.mark.parametrize("port", [21, 22])
    def test_client_list_files(self, stub_client, port):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=port,
        ) as client:
            file_list = client.list_files(dir="bar")
        assert len(file_list) > 0
        assert file_list[0] == "foo.mrc"

    def test_client_put_file_ftp(self, stub_client):
        client = Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=21,
        )
        with pytest.raises(NotImplementedError) as exc:
            client.put_file(file="foo.mrc", file_stream=io.BytesIO(b""), dir="bar")
        assert (
            str(exc.value)
            == "Writing to FTP server not implemented for vendor_file_cli. Use SFTP."
        )

    def test_client_put_file_sftp(self, stub_client, caplog):
        with Client(
            host="ftp.testvendor.com",
            name="test",
            username="test_username",
            password="*****",
            port=22,
        ) as client:
            client.put_file(file="foo.mrc", file_stream=io.BytesIO(b""), dir="bar")
        assert "(TEST) Writing foo.mrc to `bar`" in caplog.text
