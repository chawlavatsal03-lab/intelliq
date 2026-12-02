import pandas as pd
import pytest

from intelliq.ingestion.csv_ingestor import CSVIngestor


def test_ingest_valid_csv(tmp_path):
    path = tmp_path / "valid.csv"
    pd.DataFrame({"company": ["Alpha"], "revenue": [100]}).to_csv(path, index=False)

    result = CSVIngestor().ingest(str(path))

    assert len(result) == 1
    assert result.loc[0, "company"] == "Alpha"


def test_missing_file_raises_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        CSVIngestor().ingest(str(tmp_path / "missing.csv"))


def test_invalid_extension_raises_error(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("company,revenue\nAlpha,100")

    with pytest.raises(ValueError, match="csv"):
        CSVIngestor().ingest(str(path))


def test_empty_csv_handling(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("")

    with pytest.raises((ValueError, pd.errors.EmptyDataError)):
        CSVIngestor().ingest(str(path))
