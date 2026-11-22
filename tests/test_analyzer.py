import pandas as pd
import pytest

from intelliq.analysis.analyzer import Analyzer


@pytest.fixture
def sample_data():
    return pd.DataFrame({
        "company": ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"],
        "sector": ["Energy", "Water", "Energy", "Agriculture", "Water"],
        "revenue": [15000000, 8500000, 22000000, 12000000, 18000000]
    })


@pytest.fixture
def analyzer(sample_data):
    return Analyzer(sample_data)


def test_total_revenue(analyzer):
    assert analyzer.total_revenue() == 75500000


def test_average_revenue(analyzer):
    assert analyzer.average_revenue() == pytest.approx(15100000)


def test_median_revenue(analyzer):
    assert analyzer.median_revenue() == 15000000


def test_highest_revenue_company(analyzer):
    result = analyzer.highest_revenue_company()

    assert result["company"] == "Gamma"
    assert result["revenue"] == 22000000


def test_lowest_revenue_company(analyzer):
    result = analyzer.lowest_revenue_company()

    assert result["company"] == "Beta"
    assert result["revenue"] == 8500000


def test_revenue_ranking(analyzer):
    result = analyzer.revenue_ranking()

    assert result["company"].tolist() == [
        "Gamma", "Epsilon", "Alpha", "Delta", "Beta"
    ]


def test_revenue_by_sector(analyzer):
    result = analyzer.revenue_by_sector()

    expected = {
        "Energy": 37000000,
        "Water": 26500000,
        "Agriculture": 12000000
    }

    actual = dict(zip(result["sector"], result["revenue"]))

    assert actual == expected


def test_average_revenue_by_sector(analyzer):
    result = analyzer.average_revenue_by_sector()

    expected = {
        "Energy": 18500000,
        "Water": 13250000,
        "Agriculture": 12000000
    }

    actual = dict(zip(result["sector"], result["revenue"]))

    assert actual == expected


def test_companies_by_sector(analyzer):
    result = analyzer.companies_by_sector()

    expected = {
        "Energy": 2,
        "Water": 2,
        "Agriculture": 1
    }

    actual = dict(zip(result["sector"], result["company_count"]))

    assert actual == expected