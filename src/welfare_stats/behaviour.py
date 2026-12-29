"""Checks and counts for coded behaviour."""

import pandas as pd

FLAG_COLUMNS = ["subject_id", "field", "issue"]


def find_missing_rows(behaviour: pd.DataFrame, subject_ids: list[str]) -> pd.DataFrame:
    """Return one flag for each animal and behaviour pair that has no row."""
    pairs = set(zip(behaviour["subject_id"], behaviour["behaviour"], strict=True))
    rows = []
    for subject_id in subject_ids:
        for name in behaviour["behaviour"].unique():
            if (subject_id, name) not in pairs:
                rows.append({"subject_id": subject_id, "field": name, "issue": "missing row"})
    return pd.DataFrame(rows, columns=FLAG_COLUMNS)


def count_showing(table: pd.DataFrame, groups: list[str]) -> pd.DataFrame:
    """Count the animals of each group that show each behaviour."""
    rows = []
    for name in table["behaviour"].unique():
        part = table[table["behaviour"] == name]
        row = {"behaviour": name}
        for group in groups:
            values = part.loc[part["group"] == group, "value"]
            row[f"n_shown_{group}"] = int((values > 0).sum())
        rows.append(row)
    return pd.DataFrame(rows)
