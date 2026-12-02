
from intelliq.ingestion.csv_ingestor import CSVIngestor
from intelliq.validation.data_validator import DataValidator
from intelliq.cleaning.data_cleaner import DataCleaner
from intelliq.cleaning.transformer import DataTransformer
from intelliq.analysis.analyzer import Analyzer
from intelliq.output.report_generator import ReportGenerator
from intelliq.logging import setup_logger


class DataPipeline:
    """Orchestrate the complete INTELLIQ data processing workflow."""

    def __init__(
        self,
        save_outputs=False,
        processed_dir="data/processed",
        reports_dir="reports",
    ):
        self.logger = setup_logger()

        self.ingestor = CSVIngestor()
        self.validator = DataValidator()
        self.cleaner = DataCleaner()
        self.transformer = DataTransformer()

        self.save_outputs = save_outputs
        self.processed_dir = ReportGenerator(processed_dir)
        self.reports_dir = ReportGenerator(reports_dir)

    def run(self, file_path: str) -> dict:
        """Execute the complete data pipeline."""

        self.logger.info("Pipeline started | File: %s", file_path)

        try:
            # 1. Ingestion
            raw_data = self.ingestor.ingest(file_path)
            self.logger.info(
                "Ingestion completed | Rows: %d | Columns: %d",
                *raw_data.shape,
            )

            # 2. Validation
            validation_results = self.validator.validate(raw_data)

            if not validation_results["validation_passed"]:
                raise ValueError(
                    "Data validation failed. "
                    f"Validation results: {validation_results}"
                )

            self.logger.info("Validation passed")

            # 3. Cleaning
            cleaned_data = self.cleaner.clean(raw_data)
            self.logger.info(
                "Cleaning completed | Rows before: %d | Rows after: %d",
                len(raw_data),
                len(cleaned_data),
            )

            # 4. Transformation
            transformed_data = self.transformer.transform(cleaned_data)
            self.logger.info(
                "Transformation completed | Rows: %d | Columns: %d",
                *transformed_data.shape,
            )

            # 5. Analysis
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
                analysis_results.update({
                    "revenue_by_sector": analyzer.revenue_by_sector(),
                    "average_revenue_by_sector": (
                        analyzer.average_revenue_by_sector()
                    ),
                    "companies_by_sector": analyzer.companies_by_sector(),
                })

            self.logger.info("Analysis completed successfully")

            # 6. Output persistence
            if self.save_outputs:
                self.logger.info("Output persistence started")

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

                for key in (
                    "revenue_by_sector",
                    "average_revenue_by_sector",
                    "companies_by_sector",
                ):
                    if key in analysis_results:
                        self.reports_dir.export_dataframe(
                            analysis_results[key],
                            f"pipeline/{key}.csv",
                        )

                self.logger.info(
                    "Output persistence completed successfully"
                )

            self.logger.info("Pipeline completed successfully")

            return {
                "validation": validation_results,
                "data": transformed_data,
                "analysis": analysis_results,
            }

        except Exception:
            self.logger.exception(
                "Pipeline failed | File: %s",
                file_path,
            )
            raise
