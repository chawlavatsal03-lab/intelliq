import json
import pandas as pd

from intelliq.output.report_generator import ReportGenerator


def test_export_cleaned_data(tmp_path):
    df = pd.DataFrame({
        "company": ["Alpha", "Beta"],
        "revenue": [10000000, 20000000]
    })

    generator = ReportGenerator(output_dir=str(tmp_path))
    file_path = generator.export_cleaned_data(df)

    assert file_path.exists()
    exported_df = pd.read_csv(file_path)
    assert len(exported_df) == 2


def test_export_revenue_ranking(tmp_path):
    ranking = pd.DataFrame({
        "company": ["Beta", "Alpha"],
        "revenue": [20000000, 10000000]
    })

    generator = ReportGenerator(output_dir=str(tmp_path))
    file_path = generator.export_revenue_ranking(ranking)

    assert file_path.exists()
    exported_df = pd.read_csv(file_path)
    assert exported_df.iloc[0]["company"] == "Beta"


def test_export_sector_report(tmp_path):
    sector_data = pd.DataFrame({
        "sector": ["Energy", "Water"],
        "revenue": [30000000, 15000000]
    })

    generator = ReportGenerator(output_dir=str(tmp_path))
    file_path = generator.export_sector_report(sector_data)

    assert file_path.exists()
    exported_df = pd.read_csv(file_path)
    assert len(exported_df) == 2


def test_export_json_report(tmp_path):
    report = {
        "total_revenue": 30000000,
        "average_revenue": 15000000,
        "revenue_by_sector": pd.DataFrame({
            "sector": ["Energy", "Water"],
            "revenue": [20000000, 10000000]
        })
    }

    generator = ReportGenerator(output_dir=str(tmp_path))
    file_path = generator.export_json_report(report)

    assert file_path.exists()

    with open(file_path, "r", encoding="utf-8") as file:
        exported_report = json.load(file)

    assert exported_report["total_revenue"] == 30000000
    assert len(exported_report["revenue_by_sector"]) == 2