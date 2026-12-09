"""Validation functions for commands."""

import datetime
import io
import logging
from collections import defaultdict
from typing import Any

from pydantic import ValidationError
from pymarc import Record
from record_validator.marc_errors import MarcValidationError
from record_validator.marc_models import RecordModel

from vendor_file_cli.utils import (
    get_control_number,
    read_marc_file_stream,
    write_data_to_sheet,
)

logger = logging.getLogger(__name__)


def validate_file(file: str, file_stream: io.BytesIO, vendor: str, test: bool) -> dict:
    """Validate a file of MARC records and output to google sheet.

    Args:
        file: name of file to validate
        file_stream: `io.BytesIO` object representing the file data to validate.
        vendor: name of vendor to validate file for.
        test: whether to run in test mode (ie. whether to write to test spreadsheet)

    Returns:
        dictionary containing validation results.

    """
    if "AMALIVRE" in vendor.upper():
        vendor_code = "AUXAM"
    elif "EASTVIEW" in vendor.upper():
        vendor_code = "EVP"
    elif "LEILA" in vendor.upper():
        vendor_code = "LEILA"
    else:
        vendor_code = vendor.upper()
    record_count = len(list(read_marc_file_stream(file_stream)))
    reader = read_marc_file_stream(file_stream)
    record_n = 1
    out_dict = defaultdict(list)
    for record in reader:
        validation_data = validate_single_record(record)
        validation_data.update(
            {
                "record_number": f"{record_n} of {record_count}",
                "control_number": get_control_number(record),
                "file_name": file,
                "vendor_code": vendor_code,
                "validation_date": datetime.datetime.now().strftime(
                    "%Y-%m-%d %I:%M:%S"
                ),
            }
        )
        for k, v in validation_data.items():
            out_dict[k].append(str(v))
        record_n += 1
    write_data_to_sheet(out_dict, test=test)
    return out_dict


def validate_single_record(record: Record) -> dict[str, Any]:
    """Validate a single MARC record.

    If the record is invalid, return a dictionary with the error information.
    If the record is valid, return a dictionary with the validation information.

    Args:
        record: `pymarc.Record` object representing the record to validate.

    Returns:
        dictionary with validation output.

    """
    out: dict[str, Any]
    try:
        RecordModel(leader=str(record.leader), fields=record.fields)
        out = {"valid": True}
    except ValidationError as e:
        out = {"valid": False}
        marc_errors = MarcValidationError(e.errors())
        out.update(marc_errors.to_dict())
        out.update(
            {
                "missing_field_count": len(marc_errors.missing_fields),
                "invalid_field_count": len(marc_errors.invalid_fields),
                "extra_field_count": len(marc_errors.extra_fields),
            }
        )
    for field in [
        i
        for i in [
            "error_count",
            "missing_field_count",
            "extra_field_count",
            "invalid_field_count",
            "missing_fields",
            "extra_fields",
            "invalid_fields",
            "order_item_mismatches",
        ]
        if i not in out
    ]:
        out[field] = ""
    return out
