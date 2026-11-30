from pathlib import Path
import pandas as pd


class ReviewAnalyzer:

    def __init__(self):
        self.project_root = Path(__file__).resolve().parents[3]
        self.data_dir = self.project_root / "data" / "olist"

        self.reviews = None
        self.orders = None
        self.order_items = None
        self.products = None
        self.customers = None
        self.category_translation = None

        self.latest_reviews = None
        self.review_analysis = None
        self.category_review_analysis = None

        self.validated_delivery_orders = None
        self.delivery_review_analysis = None

    # ---------------------------------------------------------
    # LOAD DATA
    # ---------------------------------------------------------

    def load_data(self):

        self.reviews = pd.read_csv(
            self.data_dir / "olist_order_reviews_dataset.csv"
        )

        self.orders = pd.read_csv(
            self.data_dir / "olist_orders_dataset.csv"
        )

        self.order_items = pd.read_csv(
            self.data_dir / "olist_order_items_dataset.csv"
        )

        self.products = pd.read_csv(
            self.data_dir / "olist_products_dataset.csv"
        )

        self.customers = pd.read_csv(
            self.data_dir / "olist_customers_dataset.csv"
        )

        self.category_translation = pd.read_csv(
            self.data_dir / "product_category_name_translation.csv"
        )

        print("Review analysis datasets loaded successfully.")

    # ---------------------------------------------------------
    # PREPARE DATA
    # ---------------------------------------------------------

    def prepare_data(self):

        # -----------------------------------------------------
        # TIMESTAMP CONVERSION
        # -----------------------------------------------------

        timestamp_columns = [
            "review_creation_date",
            "review_answer_timestamp",
        ]

        for column in timestamp_columns:
            self.reviews[column] = pd.to_datetime(
                self.reviews[column],
                errors="coerce"
            )

        order_timestamp_columns = [
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]

        for column in order_timestamp_columns:
            self.orders[column] = pd.to_datetime(
                self.orders[column],
                errors="coerce"
            )

        # -----------------------------------------------------
        # REVIEW INTEGRITY AUDIT
        # -----------------------------------------------------

        duplicate_review_ids = self.reviews[
            self.reviews["review_id"].duplicated(keep=False)
        ]

        duplicate_review_id_count = (
            duplicate_review_ids["review_id"].nunique()
        )

        duplicate_review_rows = len(duplicate_review_ids)

        missing_review_ids = self.reviews["review_id"].isna().sum()

        missing_scores = self.reviews["review_score"].isna().sum()

        duplicate_order_review_rows = self.reviews[
            self.reviews["order_id"].duplicated(keep=False)
        ]

        multiple_review_orders = (
            duplicate_order_review_rows["order_id"].nunique()
        )

        print("\nREVIEW DATA INTEGRITY AUDIT")
        print("-" * 60)

        print(f"Raw Review Records: {len(self.reviews):,}")
        print(
            f"Unique Review IDs: "
            f"{self.reviews['review_id'].nunique():,}"
        )
        print(
            f"Duplicate Review ID Groups: "
            f"{duplicate_review_id_count:,}"
        )
        print(
            f"Rows with Duplicate Review IDs: "
            f"{duplicate_review_rows:,}"
        )
        print(f"Missing Review IDs: {missing_review_ids:,}")
        print(f"Missing Review Scores: {missing_scores:,}")
        print(
            f"Orders with Multiple Review Records: "
            f"{multiple_review_orders:,}"
        )

        # -----------------------------------------------------
        # LATEST REVIEW PER ORDER
        # -----------------------------------------------------

        self.latest_reviews = (
            self.reviews
            .sort_values(
                [
                    "review_answer_timestamp",
                    "review_creation_date",
                    "review_id",
                ],
                na_position="first"
            )
            .drop_duplicates(
                subset="order_id",
                keep="last"
            )
            .copy()
        )

        self.latest_reviews["satisfaction_category"] = (
            self.latest_reviews["review_score"]
            .map({
                1: "Negative",
                2: "Negative",
                3: "Neutral",
                4: "Positive",
                5: "Positive",
            })
        )

        # -----------------------------------------------------
        # MAIN ORDER-LEVEL REVIEW DATASET
        # -----------------------------------------------------

        order_columns = [
            "order_id",
            "order_status",
            "customer_id",
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ]

        self.review_analysis = self.latest_reviews.merge(
            self.orders[order_columns],
            on="order_id",
            how="left",
            validate="many_to_one"
        )

        # -----------------------------------------------------
        # VALIDATED DELIVERY POPULATION
        # -----------------------------------------------------

        delivered_orders = self.orders[
            self.orders["order_status"] == "delivered"
        ].copy()

        delivered_orders["actual_delivery_days"] = (
            delivered_orders["order_delivered_customer_date"]
            - delivered_orders["order_purchase_timestamp"]
        ).dt.total_seconds() / 86400

        delivered_orders["delivery_delay_days"] = (
            delivered_orders["order_delivered_customer_date"]
            - delivered_orders["order_estimated_delivery_date"]
        ).dt.total_seconds() / 86400

        self.validated_delivery_orders = delivered_orders[
            delivered_orders["order_purchase_timestamp"].notna()
            & delivered_orders["order_delivered_customer_date"].notna()
            & delivered_orders["order_estimated_delivery_date"].notna()
            & (delivered_orders["actual_delivery_days"] >= 0)
        ].copy()

        # -----------------------------------------------------
        # DELIVERY REVIEW DATASET
        # Uses the same validated delivered-order population
        # as the Cross-Domain Analyzer
        # -----------------------------------------------------

        self.delivery_review_analysis = self.latest_reviews.merge(
            self.validated_delivery_orders[
                [
                    "order_id",
                    "order_purchase_timestamp",
                    "order_delivered_customer_date",
                    "order_estimated_delivery_date",
                    "actual_delivery_days",
                    "delivery_delay_days",
                ]
            ],
            on="order_id",
            how="inner",
            validate="one_to_one"
        )

        # -----------------------------------------------------
        # DELIVERY TIMING CATEGORIES
        # -----------------------------------------------------

        self.delivery_review_analysis["delivery_timing"] = pd.cut(
            self.delivery_review_analysis["delivery_delay_days"],
            bins=[
                float("-inf"),
                -10,
                -3,
                0,
                3,
                7,
                15,
                float("inf"),
            ],
            labels=[
                "10+ Days Early",
                "3-10 Days Early",
                "0-3 Days Early",
                "1-3 Days Late",
                "4-7 Days Late",
                "8-15 Days Late",
                "15+ Days Late",
            ],
            right=True,
            include_lowest=True,
        )

        # -----------------------------------------------------
        # CUSTOMER GEOGRAPHY
        # -----------------------------------------------------

        customer_location = (
            self.customers[
                ["customer_id", "customer_state", "customer_city"]
            ]
            .drop_duplicates(subset="customer_id")
        )

        self.review_analysis = self.review_analysis.merge(
            customer_location,
            on="customer_id",
            how="left",
            validate="many_to_one"
        )

        # -----------------------------------------------------
        # MONTHLY ANALYSIS
        # -----------------------------------------------------

        self.review_analysis["review_month"] = (
            self.review_analysis["review_creation_date"]
            .dt.to_period("M")
            .astype(str)
        )

        # -----------------------------------------------------
        # CATEGORY REVIEW DATASET
        # -----------------------------------------------------

        category_data = self.order_items.merge(
            self.products[
                ["product_id", "product_category_name"]
            ],
            on="product_id",
            how="left",
            validate="many_to_one"
        )

        category_data = category_data.merge(
            self.category_translation,
            on="product_category_name",
            how="left",
            validate="many_to_one"
        )

        category_data["product_category_name_english"] = (
            category_data["product_category_name_english"]
            .fillna(category_data["product_category_name"])
            .fillna("Unknown")
        )

        category_orders = (
            category_data[
                ["order_id", "product_category_name_english"]
            ]
            .drop_duplicates()
        )

        self.category_review_analysis = self.latest_reviews.merge(
            category_orders,
            on="order_id",
            how="inner",
            validate="many_to_many"
        )

        print("Review dataset prepared successfully.")

        print(
            f"Validated Delivered Orders: "
            f"{len(self.validated_delivery_orders):,}"
        )

        print(
            f"Validated Delivered Orders with Reviews: "
            f"{len(self.delivery_review_analysis):,}"
        )

    # ---------------------------------------------------------
    # KPI REPORT
    # ---------------------------------------------------------

    def report_kpis(self):

        reviews = self.latest_reviews

        total_reviews = len(reviews)

        valid_scores = reviews["review_score"].dropna()

        positive = reviews[
            reviews["review_score"].isin([4, 5])
        ]

        neutral = reviews[
            reviews["review_score"] == 3
        ]

        negative = reviews[
            reviews["review_score"].isin([1, 2])
        ]

        score_denominator = len(valid_scores)

        positive_pct = (
            len(positive) / score_denominator * 100
            if score_denominator else 0
        )

        neutral_pct = (
            len(neutral) / score_denominator * 100
            if score_denominator else 0
        )

        negative_pct = (
            len(negative) / score_denominator * 100
            if score_denominator else 0
        )

        print("\n" + "=" * 60)
        print("INTELLIQ | REVIEW & CUSTOMER SATISFACTION ANALYSIS")
        print("=" * 60)

        print("\nCUSTOMER REVIEW KPIs")
        print("-" * 60)

        print(f"Total Latest Reviews: {total_reviews:,}")
        print(f"Valid Review Scores: {len(valid_scores):,}")
        print(f"Missing Review Scores: {total_reviews - score_denominator:,}")
        print(f"Average Review Score: {valid_scores.mean():.2f}/5")
        print(f"Median Review Score: {valid_scores.median():.2f}/5")

        print(
            f"\nPositive Reviews (4-5): {len(positive):,} "
            f"({positive_pct:.2f}%)"
        )

        print(
            f"Neutral Reviews (3): {len(neutral):,} "
            f"({neutral_pct:.2f}%)"
        )

        print(
            f"Negative Reviews (1-2): {len(negative):,} "
            f"({negative_pct:.2f}%)"
        )

    # ---------------------------------------------------------
    # REVIEW DISTRIBUTION
    # ---------------------------------------------------------

    def report_score_distribution(self):

        distribution = (
            self.latest_reviews["review_score"]
            .value_counts()
            .sort_index()
        )

        total = distribution.sum()

        print("\nREVIEW SCORE DISTRIBUTION")
        print("-" * 60)

        for score, count in distribution.items():

            percentage = count / total * 100

            print(
                f"{score} Star: {count:,} "
                f"({percentage:.2f}%)"
            )

    # ---------------------------------------------------------
    # CATEGORY SATISFACTION
    # ---------------------------------------------------------

    def report_category_reviews(self):

        category_analysis = (
            self.category_review_analysis
            .dropna(subset=["product_category_name_english"])
            .groupby("product_category_name_english")
            .agg(
                review_count=("review_score", "count"),
                average_review_score=("review_score", "mean"),
                negative_reviews=(
                    "review_score",
                    lambda x: (x <= 2).sum()
                ),
                positive_reviews=(
                    "review_score",
                    lambda x: (x >= 4).sum()
                )
            )
        )

        category_analysis["negative_review_pct"] = (
            category_analysis["negative_reviews"]
            / category_analysis["review_count"]
            * 100
        )

        category_analysis["positive_review_pct"] = (
            category_analysis["positive_reviews"]
            / category_analysis["review_count"]
            * 100
        )

        reliable_categories = category_analysis[
            category_analysis["review_count"] >= 100
        ]

        print("\nCATEGORY CUSTOMER SATISFACTION")
        print("-" * 60)

        print("Minimum category sample size: 100 orders")

        print("\nLOWEST-RATED CATEGORIES")

        print(
            reliable_categories
            .sort_values("average_review_score")
            .head(10)
            .round(2)
            .to_string()
        )

        print("\nHIGHEST-RATED CATEGORIES")

        print(
            reliable_categories
            .sort_values(
                "average_review_score",
                ascending=False
            )
            .head(10)
            .round(2)
            .to_string()
        )

    # ---------------------------------------------------------
    # STATE SATISFACTION
    # ---------------------------------------------------------

    def report_state_reviews(self):

        state_analysis = (
            self.review_analysis
            .dropna(subset=["customer_state"])
            .groupby("customer_state")
            .agg(
                review_count=("review_score", "count"),
                average_review_score=("review_score", "mean"),
                negative_reviews=(
                    "review_score",
                    lambda x: (x <= 2).sum()
                ),
                positive_reviews=(
                    "review_score",
                    lambda x: (x >= 4).sum()
                )
            )
        )

        state_analysis["negative_review_pct"] = (
            state_analysis["negative_reviews"]
            / state_analysis["review_count"]
            * 100
        )

        state_analysis["positive_review_pct"] = (
            state_analysis["positive_reviews"]
            / state_analysis["review_count"]
            * 100
        )

        reliable_states = state_analysis[
            state_analysis["review_count"] >= 100
        ]

        print("\nCUSTOMER SATISFACTION BY STATE")
        print("-" * 60)

        print("Minimum state sample size: 100 reviews")

        print("\nLOWEST-RATED STATES")

        print(
            reliable_states
            .sort_values("average_review_score")
            .head(10)
            .round(2)
            .to_string()
        )

        print("\nHIGHEST-RATED STATES")

        print(
            reliable_states
            .sort_values(
                "average_review_score",
                ascending=False
            )
            .head(10)
            .round(2)
            .to_string()
        )

    # ---------------------------------------------------------
    # MONTHLY SATISFACTION
    # ---------------------------------------------------------

    def report_monthly_reviews(self):

        monthly_analysis = (
            self.review_analysis
            .dropna(subset=["review_month"])
            .groupby("review_month")
            .agg(
                reviews=("review_score", "count"),
                average_review_score=("review_score", "mean"),
                negative_reviews=(
                    "review_score",
                    lambda x: (x <= 2).sum()
                ),
                positive_reviews=(
                    "review_score",
                    lambda x: (x >= 4).sum()
                )
            )
        )

        monthly_analysis["negative_review_pct"] = (
            monthly_analysis["negative_reviews"]
            / monthly_analysis["reviews"]
            * 100
        )

        monthly_analysis["positive_review_pct"] = (
            monthly_analysis["positive_reviews"]
            / monthly_analysis["reviews"]
            * 100
        )

        print("\nMONTHLY CUSTOMER SATISFACTION")
        print("-" * 60)

        print(
            monthly_analysis
            .round(2)
            .to_string()
        )

    # ---------------------------------------------------------
    # DELIVERY VS CUSTOMER SATISFACTION
    # ---------------------------------------------------------

    def report_delivery_reviews(self):

        delivery_analysis = (
            self.delivery_review_analysis
            .dropna(subset=["delivery_timing", "review_score"])
            .groupby("delivery_timing", observed=False)
            .agg(
                reviewed_orders=("review_score", "count"),
                average_review_score=("review_score", "mean"),
                negative_reviews=(
                    "review_score",
                    lambda x: (x <= 2).sum()
                ),
                positive_reviews=(
                    "review_score",
                    lambda x: (x >= 4).sum()
                )
            )
        )

        delivery_analysis["negative_review_pct"] = (
            delivery_analysis["negative_reviews"]
            / delivery_analysis["reviewed_orders"]
            * 100
        )

        delivery_analysis["positive_review_pct"] = (
            delivery_analysis["positive_reviews"]
            / delivery_analysis["reviewed_orders"]
            * 100
        )

        print("\nDELIVERY TIMING VS CUSTOMER SATISFACTION")
        print("-" * 60)

        print(
            delivery_analysis
            .round(2)
            .to_string()
        )

        # -----------------------------------------------------
        # LATE VS ON-TIME / EARLY
        # -----------------------------------------------------

        valid_delivery_reviews = self.delivery_review_analysis.dropna(
            subset=[
                "delivery_delay_days",
                "review_score"
            ]
        )

        late_orders = valid_delivery_reviews[
            valid_delivery_reviews["delivery_delay_days"] > 0
        ]

        on_time_orders = valid_delivery_reviews[
            valid_delivery_reviews["delivery_delay_days"] <= 0
        ]

        late_one_star_pct = (
            (late_orders["review_score"] == 1).mean() * 100
            if len(late_orders) else 0
        )

        on_time_one_star_pct = (
            (on_time_orders["review_score"] == 1).mean() * 100
            if len(on_time_orders) else 0
        )

        print("\nLATE VS ON-TIME DELIVERY")
        print("-" * 60)

        print(
            f"Validated Delivered Orders with Reviews: "
            f"{len(valid_delivery_reviews):,}"
        )

        print(
            f"Late Orders with Reviews: "
            f"{len(late_orders):,}"
        )

        print(
            f"On-Time/Early Orders with Reviews: "
            f"{len(on_time_orders):,}"
        )

        print(
            f"Late Delivery Average Review Score: "
            f"{late_orders['review_score'].mean():.2f}"
        )

        print(
            f"On-Time/Early Average Review Score: "
            f"{on_time_orders['review_score'].mean():.2f}"
        )

        print(
            f"Late Delivery 1-Star Rate: "
            f"{late_one_star_pct:.2f}%"
        )

        print(
            f"On-Time/Early 1-Star Rate: "
            f"{on_time_one_star_pct:.2f}%"
        )

    # ---------------------------------------------------------
    # NEGATIVE REVIEW ANALYSIS
    # ---------------------------------------------------------

    def report_negative_reviews(self):

        negative_reviews = self.review_analysis[
            self.review_analysis["review_score"].isin([1, 2])
        ]

        print("\nNEGATIVE REVIEW ANALYSIS")
        print("-" * 60)

        print(
            f"Total 1-2 Star Reviews: "
            f"{len(negative_reviews):,}"
        )

        print("\nNEGATIVE REVIEW SCORE BREAKDOWN")

        print(
            negative_reviews["review_score"]
            .value_counts()
            .sort_index()
            .to_string()
        )

        print("\nNEGATIVE REVIEWS BY DELIVERY TIMING")

        negative_delivery = (
            self.delivery_review_analysis[
                self.delivery_review_analysis["review_score"].isin([1, 2])
            ]
            .dropna(subset=["delivery_timing"])
            .groupby("delivery_timing", observed=False)
            .size()
        )

        print(
            negative_delivery
            .to_string()
        )

    # ---------------------------------------------------------
    # RUN ANALYSIS
    # ---------------------------------------------------------

    def run_analysis(self):

        self.load_data()
        self.prepare_data()

        self.report_kpis()
        self.report_score_distribution()
        self.report_category_reviews()
        self.report_state_reviews()
        self.report_monthly_reviews()
        self.report_delivery_reviews()
        self.report_negative_reviews()

        print("\nReview analysis completed successfully.")


if __name__ == "__main__":
    analyzer = ReviewAnalyzer()
    analyzer.run_analysis()