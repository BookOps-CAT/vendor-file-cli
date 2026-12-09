import io

import pytest
from pydantic_core import InitErrorDetails, ValidationError
from pymarc import Record

from vendor_file_cli.validator import validate_file, validate_single_record


@pytest.fixture
def mock_valid_record(monkeypatch, stub_record) -> Record:
    def mock_validation(*args, **kwargs):
        pass

    monkeypatch.setattr("vendor_file_cli.validator.RecordModel", mock_validation)
    return stub_record


@pytest.fixture
def mock_invalid_record(monkeypatch, stub_record) -> Record:
    def mock_validation(*args, **kwargs):
        errors = [InitErrorDetails(type="missing", loc=("fields", "960"), msg="foo")]
        raise ValidationError.from_exception_data("list", errors)

    monkeypatch.setattr("vendor_file_cli.validator.RecordModel", mock_validation)
    return stub_record


@pytest.mark.parametrize(
    "vendor, vendor_code",
    [
        ("amalivre_sasb", "AUXAM"),
        ("eastview", "EVP"),
        ("leila", "LEILA"),
        ("midwest_nypl", "MIDWEST_NYPL"),
    ],
)
def test_validate_file(stub_record, vendor, vendor_code, mock_sheet_service):
    out_dict = validate_file(
        file="foo.mrc",
        file_stream=io.BytesIO(stub_record.as_marc21()),
        vendor=vendor,
        test=True,
    )
    assert sorted(out_dict.keys()) == sorted(
        [
            "valid",
            "record_number",
            "control_number",
            "file_name",
            "validation_date",
            "vendor_code",
            "error_count",
            "missing_field_count",
            "missing_fields",
            "extra_field_count",
            "extra_fields",
            "invalid_field_count",
            "invalid_fields",
            "order_item_mismatches",
        ]
    )
    assert out_dict["vendor_code"] == [vendor_code]


def test_validate_single_record(mock_valid_record):
    assert validate_single_record(mock_valid_record) == {
        "valid": True,
        "error_count": "",
        "missing_field_count": "",
        "missing_fields": "",
        "extra_field_count": "",
        "extra_fields": "",
        "invalid_field_count": "",
        "invalid_fields": "",
        "order_item_mismatches": "",
    }


def test_validate_single_record_invalid(mock_invalid_record):
    assert validate_single_record(mock_invalid_record) == {
        "valid": False,
        "error_count": 1,
        "missing_field_count": 1,
        "missing_fields": ["960"],
        "extra_field_count": 0,
        "extra_fields": [],
        "invalid_field_count": 0,
        "invalid_fields": [],
        "order_item_mismatches": [],
    }
