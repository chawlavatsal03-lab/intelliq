import pandas as pd

from intelliq.cleaning.data_cleaner import DataCleaner


def test_clean_removes_duplicates():
    df = pd.DataFrame({
        " Company Name ": [
            " Alpha Technologies ",
            "Beta Water Solutions",
            "Alpha Technologies "
        ],
        " Sector ": [
            " Energy ",
            "Water",
            " Energy "
        ],
        " Revenue ": [
            15000000,
            8500000,
            15000000
        ]
    })

    cleaner = DataCleaner()
    cleaned_df = cleaner.clean(df)

    assert len(cleaned_df) == 2
    assert "company_name" in cleaned_df.columns
    assert "sector" in cleaned_df.columns
    assert "revenue" in cleaned_df.columns