import pandas as pd
import pytest

from intelliq.pipeline.pipeline import DataPipeline


@pytest.fixture
def valid_csv(tmp_path):
    file_path = tmp_path / "companies.csv"

    df = pd.DataFrame({
        "company": ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"],
        "sector": ["Energy", "Water", "Energy", "Agriculture", "Water"],
        "revenue": [15000000, 8500000, 22000000, 12000000, 18000000]
    })

    df.to_csv(file_path, index=False)
    return file_path


def test_pipeline_success(valid_csv):
    pipeline = DataPipeline()
    result = pipeline.run(str(valid_csv))

    assert result["validation"]["validation_passed"] is True
    assert len(result["data"]) == 5
    assert result["analysis"]["total_revenue"] == 75500000
    assert "revenue_by_sector" in result["analysis"]


def test_pipeline_validation_failure(tmp_path):
    file_path = tmp_path / "invalid_companies.csv"

    df = pd.DataFrame({
        "company": ["Alpha", "Beta", "Gamma"],
        "sector": ["Energy", "Water", "Energy"],
        "revenue": [15000000, None, 22000000]
    })

    df.to_csv(file_path, index=False)

    pipeline = DataPipeline()

    with pytest.raises(ValueError, match="Data validation failed"):
        pipeline.run(str(file_path))


def test_pipeline_saves_outputs(valid_csv, tmp_path):
    processed_dir = tmp_path / "processed"
    reports_dir = tmp_path / "reports"

    pipeline = DataPipeline(
        save_outputs=True,
        processed_dir=str(processed_dir),
        reports_dir=str(reports_dir),
    )

    result = pipeline.run(str(valid_csv))

    assert result["validation"]["validation_passed"] is True

    assert (
        processed_dir / "pipeline" / "transformed_data.csv"
    ).exists()

    assert (
        reports_dir / "pipeline" / "analysis_report.json"
    ).exists()

    assert (
        reports_dir / "pipeline" / "revenue_ranking.csv"
    ).exists()

    assert (
        reports_dir / "pipeline" / "revenue_by_sector.csv"
    ).exists()