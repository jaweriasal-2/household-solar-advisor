
import pandas as pd
import pytest

from survey_analysis import (
    load_survey,
    count_answers,
    count_multi_select,
    key_indicators
)


def test_valid_responses():
    survey = load_survey()

    # 49 responses, one exact duplicate removed
    assert len(survey) == 48
    assert (survey["consent"] == "Yes").all()
    assert not survey.duplicated().any()


def test_no_personal_identifiers():
    survey = load_survey()

    assert "timestamp" not in survey.columns


def test_single_choice_shares():
    survey = load_survey()
    counts = count_answers(survey, "has_solar")

    assert counts["count"].sum() == len(survey)
    assert counts["share"].sum() == pytest.approx(1)


def test_multi_select_counts(tmp_path):
    path = tmp_path / "survey.csv"
    pd.DataFrame({
        "consent": ["Yes", "Yes", "No"],
        "challenges": ["Cost, Roof", "Cost", "Cost"]
    }).to_csv(path, index=False)

    survey = load_survey(path)
    counts = count_multi_select(survey, "challenges")

    assert len(survey) == 2
    assert counts.set_index("answer")["count"].to_dict() == {
        "Cost": 2, "Roof": 1
    }


def test_key_indicators_in_range():
    kpi = key_indicators(load_survey())

    for key in ["high_concern", "has_solar", "willing_to_shift"]:
        assert 0 <= kpi[key] <= 1

    assert 1 <= kpi["average_usefulness"] <= 5
