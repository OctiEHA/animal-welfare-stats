"""Write the outputs of a run and record exactly what produced them."""

import hashlib
import json
import platform
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from . import __version__
from .data import Study

PACKAGES = ["numpy", "pandas", "scipy", "statsmodels", "matplotlib"]


def file_hash(path: Path) -> str:
    """Return the SHA-256 hash of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_info(study: Study, flags: pd.DataFrame, model: dict) -> dict:
    """Collect input hashes, versions, exclusions and model details of a run."""
    return {
        "study": study.config["study"],
        "run_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "inputs": {n: {"file": p.name, "sha256": file_hash(p)} for n, p in study.files.items()},
        "versions": {
            "python": platform.python_version(),
            "welfare-stats": __version__,
            **{p: version(p) for p in PACKAGES},
        },
        "exclusions": study.config.get("exclusions", {}),
        "n_data_flags": len(flags),
        "mixed_model": model,
    }


def format_p(p: float) -> str:
    """Format a p-value as reported in the text."""
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def summary_text(study: Study, tables: dict[str, pd.DataFrame]) -> str:
    """Write a short plain-language summary with the numbers that were computed."""
    info = study.config["study"]
    lines = [f"# {info['name']}", ""]
    if info.get("synthetic", False):
        lines += ["**Synthetic data. These numbers are not research findings.**", ""]
    lines += [f"Experimental unit: {info['unit']} (n = {len(study.subjects)}).", ""]
    lines += [f"Data flags: {len(tables['data_flags'])} (see `data_flags.csv`).", ""]

    if "repeated_between" in tables:
        lines += [f"## Between groups ({study.groups[1]} vs {study.groups[0]})", ""]
        for r in tables["repeated_between"].itertuples():
            effect = f"{r.effect_type} = {r.effect:+.2f}"
            lines.append(f"- {r.timepoint}: {r.test}, {format_p(r.p)}, {effect}")
        lines.append("")
    if len(tables["repeated_friedman"]):
        lines += ["## Change over time", ""]
        for r in tables["repeated_friedman"].itertuples():
            lines.append(
                f"- {r.group}: Friedman chi2({r.df}) = {r.chi2:.2f}, {format_p(r.p)}, n = {r.n}"
            )
        lines.append("")
    if "behaviour" in tables:
        results = tables["behaviour"]
        alpha = study.config["analysis"]["alpha"]
        raw, corrected = (results["p"] < alpha).sum(), (results["p_fdr"] < alpha).sum()
        lines += ["## Behaviour", ""]
        lines.append(f"- {raw} of {len(results)} differ before correction, {corrected} after FDR.")
        lines.append("")
    return "\n".join(lines)


def write_outputs(folder: Path, study: Study, tables: dict[str, pd.DataFrame], model: dict) -> None:
    """Write tables, summary and run record."""
    for name, table in tables.items():
        table.to_csv(folder / f"{name}.csv", index=False, float_format="%.6g")
    (folder / "summary.md").write_text(summary_text(study, tables), encoding="utf-8")
    record = run_info(study, tables["data_flags"], model)
    (folder / "run_info.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
