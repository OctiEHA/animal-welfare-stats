"""Command line: welfare-stats CONFIG [--output FOLDER]."""

import argparse
from pathlib import Path

from . import inference, models, plots, quality, report
from .behaviour import count_showing
from .data import average_replicates, load_study, normalise_behaviour


def run(config_path: str | Path, output: str | Path) -> Path:
    """Run the full analysis of one study and return the output folder."""
    study = load_study(config_path)
    folder = Path(output) / Path(config_path).stem
    folder.mkdir(parents=True, exist_ok=True)

    # 1. Quality control comes before any test
    flags = quality.check_study(study)
    blocking = quality.blocking_flags(flags)
    if len(blocking):
        raise ValueError("Solve these problems first:\n" + blocking.to_string(index=False))

    # 2. Repeated measure: one value per subject and timepoint
    repeated = average_replicates(study)
    friedman, pairwise = inference.within_subjects(repeated, study.timepoints)
    fixed, model = models.fit_repeated_model(repeated, study.groups, study.timepoints)
    tables = {
        "data_flags": flags,
        "repeated_friedman": friedman,
        "repeated_pairwise": pairwise,
        "repeated_mixed_model": fixed,
    }
    two_groups = len(study.groups) == 2
    if two_groups:
        ordered = repeated.set_index("timepoint").loc[study.timepoints].reset_index()
        tables["repeated_between"] = inference.between_groups(ordered, "timepoint", study.groups)
    label = study.config["repeated"]["label"]
    figure = plots.plot_repeated(repeated, study.groups, study.timepoints, label)
    plots.save_figure(figure, folder, "figure1_repeated_measure")

    # 3. Behaviour: many outcomes in parallel, so FDR correction
    if study.behaviour is not None and two_groups:
        behaviour = normalise_behaviour(study)
        results = inference.between_groups(behaviour, "behaviour", study.groups)
        shown = count_showing(behaviour, study.groups)
        tables["behaviour"] = inference.adjust_fdr(results).merge(shown, on="behaviour")
        plots.save_figure(
            plots.plot_behaviour(behaviour, study.groups), folder, "figure2_behaviour"
        )

    report.write_outputs(folder, study, tables, model)
    return folder


def main() -> None:
    """Parse the arguments and run."""
    parser = argparse.ArgumentParser(description="Analyse one study from its TOML configuration.")
    parser.add_argument("config", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    folder = run(args.config, args.output)
    print((folder / "summary.md").read_text(encoding="utf-8"))
    print(f"Outputs written to {folder}")


if __name__ == "__main__":
    main()
