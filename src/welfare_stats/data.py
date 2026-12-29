"""Load a study: one TOML configuration and up to three tidy CSV tables.

Input files are only read. Exclusions live in the configuration, each with a reason.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {
    "subjects": ["subject_id", "group"],
    "repeated": ["subject_id", "timepoint", "replicate", "value"],
    "behaviour": ["subject_id", "behaviour", "kind", "amount", "observed_s"],
}


@dataclass
class Study:
    """Configuration and raw tables of one study."""

    config: dict
    files: dict[str, Path]
    subjects: pd.DataFrame
    repeated: pd.DataFrame
    behaviour: pd.DataFrame | None

    @property
    def groups(self) -> list[str]:
        """Group labels, reference group first."""
        return self.config["design"]["groups"]

    @property
    def timepoints(self) -> list[str]:
        """Timepoint labels in order, baseline first."""
        return self.config["design"]["timepoints"]


def read_table(path: Path, name: str) -> pd.DataFrame:
    """Read a CSV and stop if a required column is missing."""
    table = pd.read_csv(path, dtype={"subject_id": str})
    missing = [c for c in REQUIRED_COLUMNS[name] if c not in table.columns]
    if missing:
        raise ValueError(f"{path.name}: missing columns {missing}")
    return table


def load_study(config_path: str | Path) -> Study:
    """Load a study. Data paths are relative to the configuration file."""
    config_path = Path(config_path).resolve()
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    files = {name: config_path.parent / rel for name, rel in config["data"].items()}
    tables = {name: read_table(path, name) for name, path in files.items()}

    excluded = config.get("exclusions", {})
    known = set(tables["subjects"]["subject_id"])
    unknown = [subject_id for subject_id in excluded if subject_id not in known]
    if unknown:
        raise ValueError(f"Excluded but not in the subjects table: {unknown}")
    tables = {name: t[~t["subject_id"].isin(list(excluded))] for name, t in tables.items()}

    return Study(
        config=config,
        files={"config": config_path, **files},
        subjects=tables["subjects"].reset_index(drop=True),
        repeated=tables["repeated"].reset_index(drop=True),
        behaviour=tables["behaviour"].reset_index(drop=True) if "behaviour" in tables else None,
    )


def average_replicates(study: Study) -> pd.DataFrame:
    """Reduce replicates to one value per subject and timepoint, and add the group.

    The subject is the experimental unit, so replicates never enter a test as separate rows.
    """
    means = (
        study.repeated.dropna(subset=["value"])
        .groupby(["subject_id", "timepoint"], as_index=False)
        .agg(value=("value", "mean"), n_replicates=("value", "size"))
    )
    return means.merge(study.subjects[["subject_id", "group"]], on="subject_id", validate="m:1")


def normalise_behaviour(study: Study) -> pd.DataFrame:
    """Express states as % of the observed time and events as counts per minute."""
    table = study.behaviour.copy()
    is_state = table["kind"] == "state"
    share = 100 * table["amount"] / table["observed_s"]
    rate = 60 * table["amount"] / table["observed_s"]
    table["value"] = share.where(is_state, rate)
    return table.merge(study.subjects[["subject_id", "group"]], on="subject_id", validate="m:1")
