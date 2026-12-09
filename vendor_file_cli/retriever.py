"""Validation functions for commands."""

import datetime
import logging
import os

from vendor_file_cli.client import Client
from vendor_file_cli.validator import validate_file

logger = logging.getLogger(__name__)


def get_single_file(
    vendor: str, file: str, vendor_client: Client, nsdrop_client: Client, test: bool
) -> None:
    """Get a file from a vendor server and copy it to the vendor's NSDROP directory.

    Validates the file if the vendor is EASTVIEW, LEILA, or AMALIVRE_SASB.

    Args:
        vendor: name of vendor
        file: file to retrieve as a string
        vendor_client: `Client` object for the vendor server
        nsdrop_client: `Client` object for the NSDROP server
        test: whether to run in test mode (ie. whether to write to test spreadsheet)

    Returns:
        None

    """
    remote_dir = os.environ[f"{vendor.upper()}_SRC"]
    nsdrop_dir = f"NSDROP/vendor_records/{vendor.lower()}"
    fetched_file = vendor_client.get_file(file=file, dir=remote_dir)
    nsdrop_client.put_file(file=file, file_stream=fetched_file, dir=nsdrop_dir)
    if vendor.upper() in ["EASTVIEW", "LEILA", "AMALIVRE_SASB"]:
        logger.debug(f"({nsdrop_client.name}) Validating {vendor} file: {file}")
        validate_file(file=file, file_stream=fetched_file, vendor=vendor, test=test)


def get_vendor_file_list(
    vendor: str,
    timedelta: datetime.timedelta,
    nsdrop_client: Client,
    vendor_client: Client,
) -> list[str]:
    """Create list of files to retrieve from vendor server.

    Compares list of files on vendor server to list of files in vendor's
    directory on NSDROP. Only includes files that are not already present in
    the NSDROP directory. The list of files is filtered based on the timedelta provided.

    Args:
        vendor: name of vendor
        timedelta: timedelta object representing the time period to retrieve files from
        nsdrop_client: `Client` object for the NSDROP server
        vendor_client: `Client` object for the vendor server

    Returns:
        list of files to retrieve

    """
    today = datetime.datetime.now(tz=datetime.UTC)
    vendor = vendor.upper()
    nsdrop_files = nsdrop_client.list_files(f"NSDROP/vendor_records/{vendor.lower()}")
    vendor_files = vendor_client.list_file_info(os.environ[f"{vendor}_SRC"])

    return [
        i["file_name"]
        for i in vendor_files
        if i["file_name"] not in nsdrop_files
        and datetime.datetime.fromtimestamp(i["file_mtime"], tz=datetime.UTC)
        >= today - timedelta
    ]
