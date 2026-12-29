"""The whole pipeline: quality control, unit of analysis, reproducibility and reuse."""

import shutil
from pathlib import Path

import pandas as pd
import pytest

from welfare_stats import quality
from welfare_stats.cli import run
from welfare_stats.data import average_replicates, load_study
from welfare_stats.report import file_hash

ROOT = Path(__file__).resolve().parents[1]
TWO_GROUPS = ROOT / "configs" / "synthetic_two_groups.toml"
WITHIN = ROOT / "configs" / "synthetic_within_subject.toml"


@pytest.fixture
def study_copy(tmp_path):
    """Copy the configurations and data so that a test can damage them."""
    shutil.copytree(ROOT / "configs", tmp_path / "configs")
    shutil.copytree(ROOT / "data", tmp_path / "data")
    return tmp_path / "configs" / TWO_GROUPS.name


def damage(config: Path, table: str, change) -> None:
    """Apply `change` to one data table of a copied study."""
    path = load_study(config).files[table]
    change(pd.read_csv(path)).to_csv(path, index=False)


def test_subject_is_the_unit_of_analysis():
    study = load_study(TWO_GROUPS)
    means = average_replicates(study)
    assert len(study.repeated) == 40 * 4 * 2
    assert len(means) == 40 * 4
    assert not means.duplicated(["subject_id", "timepoint"]).any()


def test_out_of_range_value_is_flagged_and_kept(study_copy):
    def change(table):
        table.loc[0, "value"] = 99.0
        return table

    damage(study_copy, "repeated", change)
    study = load_study(study_copy)
    assert quality.check_study(study)["issue"].str.contains("outside").any()
    assert study.repeated.loc[0, "value"] == 99.0


@pytest.mark.parametrize("table", ["subjects", "repeated", "behaviour"])
def test_duplicated_rows_stop_the_run(study_copy, tmp_path, table):
    damage(study_copy, table, lambda t: pd.concat([t, t.iloc[[0]]]))
    with pytest.raises(ValueError, match="duplicated"):
        run(study_copy, tmp_path / "out")


def test_missing_column_gives_a_clear_error(study_copy):
    damage(study_copy, "repeated", lambda t: t.drop(columns="replicate"))
    with pytest.raises(ValueError, match="missing columns"):
        load_study(study_copy)


def test_run_is_reproducible_and_leaves_inputs_unchanged(tmp_path):
    files = load_study(TWO_GROUPS).files.values()
    before = [file_hash(f) for f in files]
    first, second = run(TWO_GROUPS, tmp_path / "a"), run(TWO_GROUPS, tmp_path / "b")
    assert [file_hash(f) for f in files] == before
    tables = sorted(first.glob("*.csv"))
    assert len(tables) == 6
    for table in tables:
        assert table.read_bytes() == (second / table.name).read_bytes()


def test_same_code_runs_another_design(tmp_path):
    folder = run(WITHIN, tmp_path)
    friedman = pd.read_csv(folder / "repeated_friedman.csv")
    assert friedman["n"].item() == 14  # 15 dogs, one documented exclusion
    assert not (folder / "behaviour.csv").exists()
