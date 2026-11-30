
import pandas as pd

from intelliq.ingestion.csv_ingestor import CSVIngestor
from intelliq.validation.data_validator import DataValidator
from intelliq.cleaning.data_cleaner import DataCleaner
from intelliq.cleaning.transformer import DataTransformer
from intelliq.analysis.analyzer import Analyzer
from intelliq.output.report_generator import ReportGenerator


class DataPipeline:
    """Orchestrate the complete INTELLIQ data processing workflow."""

    def __init__(
        self,
        save_outputs: bool = False,
        processed_dir: str = "data/processed",
        reports_dir: str = "reports",
    ):
        self.ingestor = CSVIngestor()
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()

        self.save_outputs = save_outputs
        self.processed_dir = ReportGenerator(processed_dir)
        self.reports_dir = ReportGenerator(reports_dir)

    def run(self, file_path: str) -> dict:
        """Execute the complete data pipeline."""

        # 1. Ingest data
        raw_data = self.ingestor.ingest(file_path)

        # 2. Validate raw data
        validation_results = self.validator.validate(raw_data)

        if not validation_results["validation_passed"]:
            raise ValueError(
                "Data validation failed. "
                f"Validation results: {validation_results}"
            )

        # 3. Clean data
        cleaned_data = self.cleaner.clean(raw_data)

        # 4. Transform data
        transformed_data = self.transformer.transform(cleaned_data)

        # 5. Analyze data
        analyzer = Analyzer(transformed_data)

        analysis_results = {
            "total_revenue": analyzer.total_revenue(),
            "average_revenue": analyzer.average_revenue(),
            "median_revenue": analyzer.median_revenue(),
            "highest_revenue_company": analyzer.highest_revenue_company(),
            "lowest_revenue_company": analyzer.lowest_revenue_company(),
            "revenue_ranking": analyzer.revenue_ranking(),
        }

        if "sector" in transformed_data.columns:
            analysis_results["revenue_by_sector"] = (
                analyzer.revenue_by_sector()
            )
            analysis_results["average_revenue_by_sector"] = (
                analyzer.average_revenue_by_sector()
            )
            analysis_results["companies_by_sector"] = (
                analyzer.companies_by_sector()
            )

        # 6. Persist outputs (optional)
        if self.save_outputs:
            self.processed_dir.export_dataframe(
                transformed_data,
                "pipeline/transformed_data.csv",
            )

            self.reports_dir.export_json_report(
                analysis_results,
                "pipeline/analysis_report.json",
            )

            self.reports_dir.export_dataframe(
                analysis_results["revenue_ranking"],
                "pipeline/revenue_ranking.csv",
            )

            if "revenue_by_sector" in analysis_results:
                self.reports_dir.export_dataframe(
                    analysis_results["revenue_by_sector"],
                    "pipeline/revenue_by_sector.csv",
                )

            if "average_revenue_by_sector" in analysis_results:
                self.reports_dir.export_dataframe(
                    analysis_results["average_revenue_by_sector"],
                    "pipeline/average_revenue_by_sector.csv",
                )

            if "companies_by_sector" in analysis_results:
                self.reports_dir.export_dataframe(
                    analysis_results["companies_by_sector"],
                    "pipeline/companies_by_sector.csv",
                )

        # 7. Return results
        return {
            "validation": validation_results,
            "data": transformed_data,
            "analysis": analysis_results,
        }
