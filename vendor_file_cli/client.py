"""Classes that allow for interactions with remote storage via ftp and sftp."""

import datetime
import ftplib
import io
import logging
import os
from typing import Any, Self

import paramiko

logger = logging.getLogger(__name__)


class Client:
    """FTP/SFTP Client for interacting with remote storage."""

    def __init__(
        self, name: str, username: str, password: str, host: str, port: str | int
    ) -> None:
        """Initialize Client instance.

        Args:
            name:
                name of server or vendor (eg. 'leila', 'nsdrop'). primarily
                used in logging to track client activity.
            username:
                username for server
            password:
                password for server
            host:
                server address
            port:
                port number for server. 21 for FTP, 22 for SFTP

        """
        self.name = name.upper()
        self.host = host
        self.port = port
        self.session = self._connect_to_server(username=username, password=password)

    def __enter__(self, *args: tuple) -> Self:
        """Open `Client` as context manager."""
        return self

    def __exit__(self, *args: object) -> None:
        """Close `Client` as context manager."""
        self.session.close()
        logger.debug(f"({self.name}) Client session closed")

    def _connect_to_server(
        self, username: str, password: str
    ) -> ftpClient | sftpClient:
        if self.port in [21, "21"]:
            client = ftpClient
        elif self.port in [22, "22"]:
            client = sftpClient
        else:
            raise ValueError(
                f"Cannot connect to server. Invalid port value: {self.port}"
            )
        logger.debug(f"({self.name}) Connecting to {self.host}")
        try:
            return client(
                host=self.host, username=username, password=password, port=self.port
            )
        except (
            ftplib.error_perm,
            ftplib.error_temp,
            paramiko.AuthenticationException,
            paramiko.SSHException,
        ) as e:
            raise ConnectionError(f"Unable to connect to {self.host}: {e}") from e

    def get_file(self, dir: str, file: str) -> io.BytesIO:
        """Get a file from FTP/SFTP."""
        return self.session.fetch_file(dir=dir, file=file)

    def list_file_info(self, dir: str) -> list[dict[str, Any]]:
        """List file metadata for all files in a directory."""
        return self.session.list_file_data(dir=dir)

    def list_files(self, dir: str) -> list[str]:
        """List all files in a directory."""
        return self.session.list_file_names(dir=dir)

    def put_file(self, dir: str, file: str, file_stream: io.BytesIO) -> None:
        """Write a file to a remote storage location."""
        logger.debug(f"({self.name}) Writing {file} to `{dir}`")
        return self.session.write_file(dir=dir, file=file, file_stream=file_stream)


class ftpClient:
    """An FTP client to use when interacting with remote storage."""

    def __init__(
        self, username: str, password: str, host: str, port: str | int
    ) -> None:
        """Initialize `ftpClient` instance.

        Args:
            username: username for server
            password: password for server
            host: server address
            port: port number for server

        """
        self.connection: ftplib.FTP = self._connect_to_server(
            username=username, password=password, host=host, port=int(port)
        )

    def _connect_to_server(
        self, username: str, password: str, host: str, port: int
    ) -> ftplib.FTP:
        """Open connection to server via FTP.

        Returns:
            `ftplib.FTP` object

        """
        ftp_client = ftplib.FTP()
        ftp_client.connect(host=host, port=port)
        ftp_client.encoding = "utf-8"
        ftp_client.login(user=username, passwd=password)
        return ftp_client

    def close(self) -> None:
        """Close connection to server."""
        self.connection.close()

    def fetch_file(self, dir: str, file: str) -> io.BytesIO:
        """Retrieve file from directory on server and return file's content as BytesIO.

        Args:
            dir:
                directory on server to fetch file from
            file:
                the name of the file to retrieve

        Returns:
            `io.BytesIO` object representing content of fetched file

        """
        fh = io.BytesIO()
        self.connection.retrbinary(f"RETR {dir}/{file}", fh.write)
        return fh

    def list_file_data(self, dir: str) -> list[dict[str, Any]]:
        """Retrieve metadata for each file in a directory.

        First an MLSD command is attempted to get file size, modification time,
        and file permissions with a single call to the server. If the server is
        not configured to allow for MLSD commands, it will return a 5xx response,
        ftplib will raise an ftplib.error_perm exception, and separate commands will
        be attempted.

        Args:
            dir: directory on server to interact with

        Returns:
            list of dictionaries representing file metadata in `dir`

        """
        try:
            dir_data = {i[0]: i[1] for i in self.connection.mlsd(dir)}
            return [
                {"file_name": k, "file_size": int(v["size"]), "file_mtime": v["modify"]}
                for k, v in dir_data.items()
                if v["type"] == "file"
            ]
        except ftplib.error_perm:
            pass
        files = []
        file_names = self.connection.nlst(dir)
        for name in file_names:
            size = self.connection.size(name)
            time = self.connection.voidcmd(f"MDTM {name}")
            mtime = int(
                datetime.datetime.strptime(time[4:], "%Y%m%d%H%M%S")
                .replace(tzinfo=datetime.UTC)
                .timestamp()
            )
            files.append(
                {
                    "file_name": os.path.basename(name),
                    "file_size": size,
                    "file_mtime": mtime,
                }
            )
        return files

    def list_file_names(self, dir: str) -> list[str]:
        """Retrieve list of files in a directory.

        Args:
            dir: directory whose files to list

        Returns:
            list of file names as strings

        """
        files = self.connection.nlst(dir)
        return [os.path.basename(i) for i in files]

    def write_file(self, dir: str, file: str, file_stream: io.BytesIO) -> None:
        """Write content to a file on server. Not implemented for FTP."""
        raise NotImplementedError(
            "Writing to FTP server not implemented for vendor_file_cli. Use SFTP."
        )


class sftpClient:
    """An SFTP client to use when interacting with remote storage."""

    def __init__(
        self, username: str, password: str, host: str, port: str | int
    ) -> None:
        """Initialize `sftpClient` instance.

        Args:
            username: username for server
            password: password for server
            host: server address
            port: port number for server

        """
        self.connection: paramiko.SFTPClient = self._connect_to_server(
            username=username, password=password, host=host, port=int(port)
        )

    def _connect_to_server(
        self, username: str, password: str, host: str, port: int
    ) -> paramiko.SFTPClient:
        """Open connection to server via SFTP.

        Returns:
            `paramiko.SFTPClient` object

        """
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.RejectPolicy())
        ssh.load_system_host_keys()
        ssh.connect(
            username=username,
            password=password,
            hostname=host,
            port=port,
            look_for_keys=False,
            allow_agent=False,
        )
        return ssh.open_sftp()

    def close(self) -> None:
        """Close connection to server."""
        self.connection.close()

    def fetch_file(self, dir: str, file: str) -> io.BytesIO:
        """Retrieve file from directory on server and return file's content as BytesIO.

        Args:
            dir:
                directory on server to fetch file from
            file:
                the name of the file to retrieve

        Returns:
            `io.BytesIO` object representing content of fetched file

        """
        fh = io.BytesIO()
        self.connection.getfo(remotepath=f"{dir}/{file}", fl=fh)
        return fh

    def list_file_data(self, dir: str) -> list[str]:
        """Retrieve metadata for each file in a directory.

        Args:
            dir: directory on server to interact with

        Args:
            dir: directory on server to interact with

        Returns:
            list of dictionaries representing file metadata in `dir`

        """
        file_metadata = self.connection.listdir_attr(dir)
        return [
            {"file_name": i.filename, "file_size": i.st_size, "file_mtime": i.st_mtime}
            for i in file_metadata
        ]

    def list_file_names(self, dir: str) -> list[str]:
        """Retrieve list of files in a directory.

        Args:
            dir: directory whose files to list

        Returns:
            list of file names as strings

        """
        return self.connection.listdir(dir)

    def write_file(self, dir: str, file: str, file_stream: io.BytesIO) -> None:
        """Write content to a file on server.

        Args:
            dir:
                directory on a server where the file should be written
            file:
                the name of the file to write
            file_stream:
                the content of the file to write as a BytesIO object

        Returns:
            None

        """
        file_stream.seek(0)
        self.connection.putfo(file_stream, remotepath=f"{dir}/{file}")
