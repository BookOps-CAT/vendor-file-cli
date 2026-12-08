import logging
import logging.config
import os

import click

from vendor_file_cli.commands import get_vendor_files
from vendor_file_cli.utils import create_logger_dict, load_creds

logger = logging.getLogger("vendor_file_cli")


@click.group
def vendor_file_cli() -> None:
    """CLI for retrieving and validating files from vendor FTP/SFTP servers."""
    if (
        not os.getenv("GITHUB_ACTIONS")
        and any("NSDROP" in i for i in os.environ.keys()) is False
    ):
        logger.debug(
            "Vendor credentials not in environment variables. Loading from file."
        )
        load_creds()
    logger_dict = create_logger_dict()
    logging.config.dictConfig(logger_dict)
    pass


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
@click.option(
    "--hours",
    "-h",
    "hours",
    default=0,
    type=int,
    help="How many hours back to retrieve files.",
)
def get_recent_vendor_files(vendor: str, days: int, hours: int) -> None:
    """
    Retrieve files from remote server for specified vendor(s).

    Args:
        vendor:
            name of vendor to retrieve files from
        days:
            number of days to go back and retrieve files from
        hours:
            number of hours to go back and retrieve files from

    Returns:
        None

    """
    get_vendor_files(vendor=vendor, days=days, hours=hours)


def main() -> None:
    vendor_file_cli()
