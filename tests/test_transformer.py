import pandas as pd

from intelliq.cleaning.transformer import DataTransformer


def test_standardize_categories():
    transformer = DataTransformer()

    df = pd.DataFrame({
        "sector": [" energy ", "WATER", "waste"]
    })

    result = transformer.standardize_categories(df, "sector")

    assert result["sector"].tolist() == ["Energy", "Water", "Waste"]


def test_convert_data_types():
    transformer = DataTransformer()

    df = pd.DataFrame({
        "revenue": ["15000000", "8500000"]
    })

    result = transformer.convert_data_types(
        df,
        {"revenue": "int64"}
    )

    assert result["revenue"].dtype == "int64"


def test_missing_column_handling():
    transformer = DataTransformer()

    df = pd.DataFrame({
        "company": ["Alpha", "Beta"]
    })

    result = transformer.standardize_categories(df, "sector")

    assert "company" in result.columns
    assert result.equals(df)


def test_original_dataframe_preserved():
    transformer = DataTransformer()

    df = pd.DataFrame({
        "sector": [" energy ", "WATER"]
    })

    original = df.copy()

    transformer.standardize_categories(df, "sector")

    assert df.equals(original)


def test_transform_pipeline():
    transformer = DataTransformer()

    df = pd.DataFrame({
        "sector": [" energy ", "WATER"]
    })

    result = transformer.transform(df)

    assert isinstance(result, pd.DataFrame)
    assert result.shape == df.shape