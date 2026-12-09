"""Utility functions used within commands."""

import io
import logging
import os
from collections.abc import Generator

import pandas as pd
import yaml
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore
from googleapiclient.discovery import build  # type: ignore
from googleapiclient.errors import HttpError  # type: ignore
from pymarc import MARCReader, Record

from vendor_file_cli.client import Client

logger = logging.getLogger(__name__)


def configure_sheet() -> Credentials:
    """Get or update credentials for google sheets API and save token to file.

    Args:
        None

    Returns:
        google.oauth2.credentials.Credentials: Credentials object for google sheet API.

    """
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/accounts.reauth",
    ]
    token_uri = "https://oauth2.googleapis.com/token"

    creds_dict = {
        "token": os.getenv("GOOGLE_SHEET_TOKEN"),
        "refresh_token": os.getenv("GOOGLE_SHEET_REFRESH_TOKEN"),
        "token_uri": token_uri,
        "client_id": os.getenv("GOOGLE_SHEET_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_SHEET_CLIENT_SECRET"),
        "scopes": scopes,
        "universe_domain": "googleapis.com",
        "account": "",
        "expiry": "2024-11-06T15:15:43.146164Z",
    }
    flow_dict = {
        "installed": {
            "client_id": os.getenv("GOOGLE_SHEET_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_SHEET_CLIENT_SECRET"),
            "project_id": "marc-record-validator",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": token_uri,
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "redirect_uris": ["http://localhost"],
        }
    }

    creds = Credentials.from_authorized_user_info(creds_dict)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        logger.debug(
            "Token for Google Sheet API not found. Running credential config flow."
        )
        flow = InstalledAppFlow.from_client_config(flow_dict, scopes)
        creds = flow.run_local_server()
    return creds


def connect(name: str) -> Client:
    """Create and return a `Client` object for the specified server.

    Args:
        name: name of server (eg. EASTVIEW, NSDROP)

    Returns:
        an open `Client` object

    """
    client_name = name.upper()
    return Client(
        name=client_name,
        username=os.environ[f"{client_name}_USER"],
        password=os.environ[f"{client_name}_PASSWORD"],
        host=os.environ[f"{client_name}_HOST"],
        port=os.environ[f"{client_name}_PORT"],
    )


def create_logger_dict() -> dict:
    """Create a dictionary to configure logger."""
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "basic": {
                "format": "%(app)s-%(asctime)s-%(filename)s-%(lineno)d-%(levelname)s-%(message)s",  # noqa: E501
                "defaults": {"app": "vendor_file_cli"},
            },
            "json": {
                "format": '{"app": "vendor_file_cli", "ascitime": "%(asctime)s", "fileName": "%(name)s", "lineno":"%(lineno)d", "levelname": "%(levelname)s", "message": "%(message)s"}'  # noqa: E501
            },
        },
        "handlers": {
            "stream": {
                "class": "logging.StreamHandler",
                "formatter": "basic",
                "level": "DEBUG",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "formatter": "basic",
                "level": "DEBUG",
                "filename": "vendor_file_cli.log",
                "maxBytes": 10 * 1024 * 1024,
                "backupCount": 5,
            },
        },
        "loggers": {
            "vendor_file_cli": {
                "handlers": ["stream", "file"],
                "level": "DEBUG",
                "propagate": False,
            }
        },
    }


def get_control_number(record: Record) -> str:
    """Get control number from MARC record to add to validation output."""
    field = record.get("001", None)
    if field is not None:
        control_number = field.data
        if control_number is not None:
            return control_number
    field_subfield_pairs = [
        ("035", "a"),
        ("020", "a"),
        ("010", "a"),
        ("022", "a"),
        ("024", "a"),
        ("852", "h"),
    ]
    for f, s in field_subfield_pairs:
        field = record.get(f, None)
        if field is not None:
            subfield = field.get(s)
            if subfield is not None:
                return subfield
    return "None"


def load_creds(config_path: str | None = None) -> None:
    """Read yaml file with credentials and set as environment variables.

    Args:
        config_path: Path to .yaml file with credentials.

    """
    try:
        if config_path is None and os.environ.get("USERPROFILE") is not None:
            config_path = os.path.join(
                os.environ["USERPROFILE"], ".cred/.sftp/connections.yaml"
            )
        if config_path is None or not os.path.exists(config_path):
            raise ValueError("Vendor credentials file not found.")
        with open(config_path, "r") as file:
            config = yaml.safe_load(file)
            if config is None:
                raise ValueError("No credentials found in config file.")
            for k, v in config.items():
                os.environ[k] = str(v)
    except ValueError as e:
        logger.error(str(e))
        raise


def read_marc_file_stream(file_obj: io.BytesIO) -> Generator[Record]:
    """Read the records contained within filestream of File object using pymarc."""
    fh = file_obj.getvalue()
    reader = MARCReader(fh)
    yield from reader


def write_data_to_sheet(values: dict, test: bool) -> None:
    """Write output of validation to google sheet.

    Args:
        values: dictionary containing validation output for a file.
        test: whether to write to test sheet.

    Returns:
        None

    """
    vendor_code = values["vendor_code"][0]
    file_name = values["file_name"][0]
    df = pd.DataFrame(
        values,
        columns=[
            "validation_date",
            "file_name",
            "vendor_code",
            "record_number",
            "control_number",
            "valid",
            "error_count",
            "missing_field_count",
            "missing_fields",
            "extra_field_count",
            "extra_fields",
            "invalid_field_count",
            "invalid_fields",
            "order_item_mismatches",
        ],
    )
    df.fillna("", inplace=True)
    body = {
        "majorDimension": "ROWS",
        "range": f"{vendor_code.upper()}!A1:O10000",
        "values": df.values.tolist(),
    }

    if test is True:
        spreadsheet_id = "1hGzVYaqxXXBSJa3GY52UFKteZgLoWBo6X0sGsTVTpFU"
    else:
        spreadsheet_id = "1ZYuhMIE1WiduV98Pdzzw7RwZ08O-sJo7HJihWVgSOhQ"

    try:
        creds = configure_sheet()
        service = build("sheets", "v4", credentials=creds, cache_discovery=False)
        result = (
            service.spreadsheets()
            .values()
            .append(
                spreadsheetId=spreadsheet_id,
                range=f"{vendor_code.upper()}!A1:O10000",
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body=body,
                includeValuesInResponse=True,
            )
            .execute()
        )
        logger.info("Data written to Google Sheet: %s", result)
        return
    except (ValueError, RefreshError) as e:
        logger.error(f"Unable to configure google sheet API credentials: {e}")
    except (HttpError, TimeoutError) as e:
        logger.error(f"Unable to send data to google sheet: {e}")
    logger.error(
        f"({vendor_code}) Validation data not written to google sheet for {file_name}."
    )
    return
