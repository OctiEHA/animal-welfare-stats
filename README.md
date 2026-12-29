# welfare-stats

[![tests](https://github.com/OctiEHA/animal-welfare-stats/actions/workflows/tests.yml/badge.svg)](https://github.com/OctiEHA/animal-welfare-stats/actions/workflows/tests.yml)

Reproducible analysis of small animal behaviour studies. It handles a physiological measure
repeated over time (for example eye temperature) together with behaviour coded from video.

A study is described in one configuration file. The same code then runs quality control, tests,
a mixed model, figures and a run record.

**The repository contains synthetic data only.** The example numbers are not research findings.

![Behaviour of two synthetic groups, one point per animal](docs/images/example_behaviour.png)

*Example output with synthetic data. Each point is one animal.*

## Why

Small behaviour studies often fail in the same places: images of one animal treated as
independent, exclusions that nobody can trace, and effect sizes with mixed signs. This package
puts those decisions in code, where they can be read and tested. They are listed with their
reasons in [docs/decisions.md](docs/decisions.md).

The main tests follow our published study of dogs with separation-related problems
([Kotianová et al., 2026](https://doi.org/10.1016/j.applanim.2026.107177)). The data of that study
is not included, and the examples do not reproduce its results.

## Run it

Python 3.11 is needed.

```bash
git clone https://github.com/OctiEHA/animal-welfare-stats.git
cd animal-welfare-stats
conda create -n welfare python=3.11
conda activate welfare
pip install -r requirements-lock.txt
pip install -e ".[dev]"
pytest
welfare-stats configs/synthetic_two_groups.toml
```

`requirements-lock.txt` has the exact versions used in the automatic tests.

## What a run gives

Results are written to `results/synthetic_two_groups/`.

| File | Content |
|---|---|
| `summary.md` | the main results in a few lines |
| `data_flags.csv` | problems found by the quality control |
| `repeated_*.csv` | tests between groups, over time, and the mixed model |
| `behaviour.csv` | one row per behaviour, with p before and after correction and the number of animals that show it |
| `figure*.png`, `figure*.pdf` | figures that show every animal |
| `run_info.json` | input hashes, package versions and exclusions |

## Use it for another study

1. Put the data in the tidy format of [data/README.md](data/README.md).
2. Copy a file from `configs/` and change the groups, timepoints and limits.
3. Run it. No code changes are needed.

Two examples show this. `synthetic_two_groups` has two groups, four timepoints and behaviour.
`synthetic_within_subject` has one group and a heart rate variability measure before, during and
after an event.

## Structure

| File | Task |
|---|---|
| `src/welfare_stats/data.py` | load tables, average replicates, normalise behaviour |
| `src/welfare_stats/quality.py` | data quality checks |
| `src/welfare_stats/behaviour.py` | checks and counts for coded behaviour |
| `src/welfare_stats/inference.py` | tests, effect sizes, multiplicity correction |
| `src/welfare_stats/models.py` | linear mixed model |
| `src/welfare_stats/plots.py` | figures that show every animal |
| `src/welfare_stats/report.py` | tables, summary and run record |
| `src/welfare_stats/cli.py` | the order of the steps |

## Behaviour checks

The run stops if

- an animal has no row for a behaviour (not shown is a row with 0), or
- an excluded ID does not exist.

## Limits

- One or two groups, and one value per animal and timepoint.
- With one group, the behaviour table is checked but not analysed.
- Mixed model p-values are Wald z tests without a small-sample correction.
- Shares of time are not independent outcomes. If one goes up, others have to go down.
- Group comparisons in an observational study show association, not cause. Behaviour alone does not
  identify an emotion.
- Inter-observer reliability and blinding are not computed here. They have to be reported with the
  data.
- It does not process raw heart rate signals. It expects one value per window.

Known problem: negative durations, and exclusive states that add up to more than 100 % of the time,
are not detected yet.

## Authorship

Octavio Emmanuel Hernández Alvarez.

An AI assistant (Claude, Anthropic) wrote the first version of this package from analysis decisions
made with me, and the specification and tests of the behaviour module. I wrote
`src/welfare_stats/behaviour.py` and its connection to the pipeline with step-by-step guidance from
Claude.

MIT License.
