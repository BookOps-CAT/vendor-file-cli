"""Commands for CLI tool."""

import datetime
import logging
import logging.config
import os

import click

from vendor_file_cli.retriever import get_single_file, get_vendor_file_list
from vendor_file_cli.utils import connect, create_logger_dict, load_creds

logger = logging.getLogger("vendor_file_cli")


@click.group
def vendor_file_cli() -> None:
    """CLI for retrieving and validating files from vendor FTP/SFTP servers."""
    if (
        not os.getenv("GITHUB_ACTIONS")
        and any("NSDROP" in i for i in os.environ) is False
    ):
        logger.debug(
            "Vendor credentials not in environment variables. Loading from file."
        )
        load_creds()
    logger_dict = create_logger_dict()
    logging.config.dictConfig(logger_dict)


@vendor_file_cli.command(
    "vendor-files", short_help="Retrieve files from remote server based on timedelta."
)
@click.option(
    "--vendor", "-v", "vendor", type=str, help="Vendor to retrieve files for."
)
@click.option(
    "--days",
    "-d",
    "days",
    default=0,
    type=int,
    help="How many days back to retrieve files.",
)
@click.option("--test", is_flag=True, help="Run in test mode.")
def get_recent_vendor_files(vendor: str, days: int, test: bool) -> None:
    """Retrieve files from remote server for specified vendor.

    Forms timedelta object from `days` and creates list of files created within
    that time delta. If `days` arg is not provided, all files that are in the
    vendor's remote directory will be included in the list. Compares that list of
    files to the list of files in the vendor's NSDROP directory only copies the files
    that are not already present in the NSDROP directory. Will validate files before
    copying if validate is True.

    Args:
        vendor:
            name of vendor to retrieve files from
        days:
            number of days to go back and retrieve files from
        test:
            whether or not to run in test mode (ie. write to test spreadsheet)

    Returns:
        None

    """
    with connect("nsdrop") as nsdrop_client, connect(vendor) as vendor_client:
        files = get_vendor_file_list(
            vendor=vendor,
            timedelta=datetime.timedelta(days=days),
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


def main() -> None:
    """CLI function."""
    vendor_file_cli()
