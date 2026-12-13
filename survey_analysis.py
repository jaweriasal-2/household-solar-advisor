
import pandas as pd

from config import SURVEY_FILE


MULTI_SELECT_COLUMNS = ["challenges", "useful_features"]


def load_survey(path=SURVEY_FILE):
    """
    Load anonymised survey responses and keep only valid ones:
    consent given, and not an exact duplicate of an earlier
    response.
    """

    df = pd.read_csv(path)

    df = df[df["consent"].str.strip().str.lower() == "yes"]

    df = df.drop_duplicates(keep="first")

    return df.reset_index(drop=True)


def count_answers(df, column, order=None):
    """
    Count answers for a single-choice question.
    Returns a table with count and share of respondents.
    """

    counts = df[column].value_counts()

    if order is not None:
        counts = counts.reindex(order, fill_value=0)

    return pd.DataFrame({
        "answer": counts.index.astype(str),
        "count": counts.values,
        "share": counts.values / len(df)
    })


def count_multi_select(df, column):
    """
    Count answers for a multi-select question.
    Shares are of respondents, so they can total over 100%.
    """

    options = (
        df[column]
        .fillna("")
        .str.split(", ")
        .explode()
        .str.strip()
    )

    counts = options[options != ""].value_counts()

    return pd.DataFrame({
        "answer": counts.index,
        "count": counts.values,
        "share": counts.values / len(df)
    })


def key_indicators(df):

    n = len(df)

    return {
        "responses": n,
        "high_concern": (df["concern_rating"] >= 4).sum() / n,
        "has_solar": (df["has_solar"] == "Yes").sum() / n,
        "planning_solar": (
            df["has_solar"] == "Currently planning to install one"
        ).sum() / n,
        "willing_to_shift": (
            df["shift_to_daytime"] == "Yes"
        ).sum() / n,
        "average_usefulness": df["usefulness_rating"].mean(),
        "finds_useful": (df["usefulness_rating"] >= 4).sum() / n
    }


if __name__ == "__main__":

    survey = load_survey()

    print("Valid responses:", len(survey))

    for key, value in key_indicators(survey).items():
        print(key, ":", round(value, 3))

    print()
    print(count_answers(survey, "peak_usage_time").to_string(index=False))
    print()
    print(count_multi_select(survey, "challenges").to_string(index=False))
