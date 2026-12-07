"""This module contains functions in CLI commands."""

import datetime
import logging
import logging.handlers

from file_retriever.errors import FileRetrieverError

from vendor_file_cli.utils import connect
from vendor_file_cli.validator import get_single_file, get_vendor_file_list

logger = logging.getLogger(__name__)


def get_vendor_files(
    vendors: list[str], days: int = 0, hours: int = 0, test: bool = False
) -> None:
    """
    Retrieve files from remote server for vendors in `vendor_list`. Forms timedelta
    object from `days` and `hours` and creates list of files created within
    that time delta. If days and hours args are not provided, all files that
    are in the vendor's remote directory will be included in the list. Compares that
    list of files to the list of files in the vendor's NSDROP directory only copies
    the files that are not already present in the NSDROP directory. Will validate files
    before copying if validate is True.

    Args:
        vendors: list of vendor names
        days: number of days to retrieve files from (default 0)
        hours: number of hours to retrieve files from (default 0)

    Returns:
        None

    """
    for vendor in vendors:
        vendor_dst = f"NSDROP/vendor_records/{vendor.lower()}"
        try:
            with connect("nsdrop") as nsdrop_client:
                with connect(vendor) as vendor_client:
                    files = get_vendor_file_list(
                        vendor=vendor,
                        timedelta=datetime.timedelta(days=days, hours=hours),
                        nsdrop_client=nsdrop_client,
                        vendor_client=vendor_client,
                    )
                    logger.info(
                        f"({vendor_client.name}) {len(files)} file(s) on "
                        f"{vendor_client.name} server to copy to NSDROP"
                    )
                    for file in files:
                        get_single_file(
                            vendor=vendor,
                            file=file,
                            vendor_client=vendor_client,
                            nsdrop_client=nsdrop_client,
                            test=test,
                        )
                    if len(files) > 0:
                        logger.info(
                            f"({nsdrop_client.name}) {len(files)} file(s) "
                            f"copied to `{vendor_dst}`"
                        )
        except FileRetrieverError:
            continue
