"""Specification of `welfare_stats.behaviour`. See docs/spec_behaviour.md."""

import shutil
from pathlib import Path

import pandas as pd
import pytest

from welfare_stats import behaviour
from welfare_stats.cli import run
from welfare_stats.data import load_study

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "synthetic_two_groups.toml"
FLAG_COLUMNS = ["subject_id", "field", "issue"]


def coded(rows):
    """Build a coded behaviour table from short rows."""
    columns = ["subject_id", "behaviour", "kind", "amount", "observed_s"]
    return pd.DataFrame(rows, columns=columns)


# 1. find_missing_rows


def test_missing_zero_row_is_found():
    table = coded(
        [
            ("A", "lying", "state", 300, 600),
            ("A", "yawning", "event", 0, 600),
            ("B", "lying", "state", 200, 600),
        ]
    )
    flags = behaviour.find_missing_rows(table, ["A", "B"])
    assert list(flags.columns) == FLAG_COLUMNS
    assert flags[["subject_id", "field"]].values.tolist() == [["B", "yawning"]]
    assert "missing row" in flags["issue"].item()


def test_animal_absent_from_the_whole_table_is_found():
    table = coded([("A", "lying", "state", 300, 600), ("A", "yawning", "event", 0, 600)])
    flags = behaviour.find_missing_rows(table, ["A", "B"])
    assert sorted(flags["field"]) == ["lying", "yawning"]
    assert set(flags["subject_id"]) == {"B"}


def test_complete_table_has_no_missing_rows():
    table = coded([("A", "lying", "state", 300, 600), ("B", "lying", "state", 0, 600)])
    flags = behaviour.find_missing_rows(table, ["A", "B"])
    assert flags.empty
    assert list(flags.columns) == FLAG_COLUMNS


# 2. count_showing


def test_count_showing_by_hand():
    table = pd.DataFrame(
        {
            "behaviour": ["yawning"] * 5,
            "group": ["control", "control", "test", "test", "test"],
            "value": [0.0, 0.0, 0.0, 0.2, 0.1],
        }
    )
    counts = behaviour.count_showing(table, ["control", "test"])
    assert counts.to_dict("records") == [
        {"behaviour": "yawning", "n_shown_control": 0, "n_shown_test": 2}
    ]


# 3. The pipeline uses them


@pytest.fixture
def study_copy(tmp_path):
    """Copy the configurations and data so that a test can damage them."""
    shutil.copytree(ROOT / "configs", tmp_path / "configs")
    shutil.copytree(ROOT / "data", tmp_path / "data")
    return tmp_path / "configs" / CONFIG


def damage(config, change):
    """Apply `change` to the behaviour table of a copied study."""
    path = load_study(config).files["behaviour"]
    change(pd.read_csv(path)).to_csv(path, index=False)


def test_run_stops_if_zeros_were_not_written(study_copy, tmp_path):
    damage(study_copy, lambda t: t[~((t["behaviour"] == "yawning") & (t["amount"] == 0))])
    with pytest.raises(ValueError, match="missing row"):
        run(study_copy, tmp_path / "out")


def test_results_report_how_many_animals_show_each_behaviour(tmp_path):
    folder = run(ROOT / "configs" / CONFIG, tmp_path)
    results = pd.read_csv(folder / "behaviour.csv")
    raw = load_study(ROOT / "configs" / CONFIG)
    shown = raw.behaviour.query("behaviour == 'yawning' and amount > 0")["subject_id"]
    groups = raw.subjects.set_index("subject_id")["group"]
    row = results.set_index("behaviour").loc["yawning"]
    assert row["n_shown_test"] == (groups[shown] == "test").sum()
    assert row["n_shown_control"] == (groups[shown] == "control").sum()


# 4. An exclusion that does not match any animal must stop the run


def test_exclusion_with_a_typo_stops_the_run(study_copy):
    text = study_copy.read_text(encoding="utf-8")
    text = text.replace('# subject_id = "reason"', 'D1 = "ill on the test day"')  # real ID: D01
    study_copy.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="D1"):
        load_study(study_copy)
