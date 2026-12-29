"""Data quality checks. They report problems and never change a value."""

import pandas as pd

from .behaviour import find_missing_rows
from .data import Study


def check_study(study: Study) -> pd.DataFrame:
    """Run all checks and return one row per problem."""
    flags: list[dict] = []

    def flag(subject_id: str, field: str, issue: str) -> None:
        flags.append({"subject_id": subject_id, "field": field, "issue": issue})

    subjects, repeated = study.subjects, study.repeated
    limits = study.config["repeated"]

    for sid in subjects.loc[subjects["subject_id"].duplicated(), "subject_id"]:
        flag(sid, "subject_id", "duplicated in subjects table")
    for sid in subjects.loc[~subjects["group"].isin(study.groups), "subject_id"]:
        flag(sid, "group", "group not listed in the configuration")

    known = set(subjects["subject_id"])
    tables = {"repeated": repeated, "behaviour": study.behaviour}
    for name, table in tables.items():
        if table is not None:
            for sid in sorted(set(table["subject_id"]) - known):
                flag(sid, name, "subject not in subjects table")

    key = ["subject_id", "timepoint", "replicate"]
    for row in repeated[repeated.duplicated(key)].itertuples():
        flag(row.subject_id, row.timepoint, f"replicate {row.replicate} duplicated")

    low, high = limits["valid_range"]
    outside = repeated["value"].notna() & ~repeated["value"].between(low, high)
    for row in repeated[outside].itertuples():
        flag(row.subject_id, row.timepoint, f"value {row.value} outside {low}-{high}")

    measured = repeated.dropna(subset=["value"]).groupby(["subject_id", "timepoint"])["value"]
    spread = measured.max() - measured.min()
    for (sid, timepoint), value in spread[spread > limits["max_replicate_spread"]].items():
        flag(sid, timepoint, f"replicates differ by {value:.2f}")

    present = set(measured.groups)
    for sid in subjects["subject_id"].unique():
        for timepoint in study.timepoints:
            if (sid, timepoint) not in present:
                flag(sid, timepoint, "no measurement")

    if study.behaviour is not None:
        coded = study.behaviour
        for row in coded[~coded["kind"].isin(["state", "event"])].itertuples():
            flag(row.subject_id, row.behaviour, f"unknown kind '{row.kind}'")
        too_long = (coded["kind"] == "state") & (coded["amount"] > coded["observed_s"])
        for row in coded[too_long].itertuples():
            flag(row.subject_id, row.behaviour, "duration longer than the observation")
        for row in coded[coded.duplicated(["subject_id", "behaviour"])].itertuples():
            flag(row.subject_id, row.behaviour, "behaviour duplicated")
        missing = find_missing_rows(coded, list(subjects["subject_id"].unique()))
        flags.extend(missing.to_dict("records"))

    return pd.DataFrame(flags, columns=["subject_id", "field", "issue"])


# Problems that would make a test wrong, not only less precise
BLOCKING = (
    "duplicated",
    "not in subjects table",
    "not listed",
    "unknown kind",
    "longer than",
    "missing row",
)


def blocking_flags(flags: pd.DataFrame) -> pd.DataFrame:
    """Return the flags that must be solved before any test is run."""
    return flags[flags["issue"].str.contains("|".join(BLOCKING))]
