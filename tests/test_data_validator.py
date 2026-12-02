import pandas as pd
import pytest

from intelliq.validation.data_validator import DataValidator


def test_valid_dataframe_passes():
    df = pd.DataFrame({"company": ["Alpha"], "revenue": [100]})
    assert DataValidator().validate(df)["validation_passed"] is True


def test_non_dataframe_raises_type_error():
    with pytest.raises(TypeError):
        DataValidator().validate([1, 2, 3])


def test_empty_dataframe_fails():
    result = DataValidator().validate(pd.DataFrame())
    assert result["validation_passed"] is False
    assert result["empty_dataset"] is True


def test_missing_values_fail_validation():
    df = pd.DataFrame({"company": ["Alpha", None]})
    result = DataValidator().validate(df)
    assert result["validation_passed"] is False
    assert result["missing_values"]["company"] == 1


def test_duplicate_rows_fail_validation():
    df = pd.DataFrame({"company": ["Alpha", "Alpha"]})
    result = DataValidator().validate(df)
    assert result["validation_passed"] is False
    assert result["duplicate_rows"] == 1
