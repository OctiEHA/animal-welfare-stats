"""Generate the synthetic example data.

The parameters were set by hand to give plausible values. They were not estimated from any
real animal, so the example shows how the code works and says nothing about dogs.
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
SEED = 2026


def repeated_table(ids, shifts, timepoints, level, sd_subject, sd_time, sd_replicate, rng):
    """Simulate two replicates per subject and timepoint around a subject-specific level."""
    rows = []
    for sid, shift in zip(ids, shifts, strict=True):
        subject = rng.normal(level, sd_subject)
        for i, timepoint in enumerate(timepoints):
            true = subject + shift[i] + rng.normal(0, sd_time)
            for replicate in (1, 2):
                rows.append((sid, timepoint, replicate, round(rng.normal(true, sd_replicate), 2)))
    return pd.DataFrame(rows, columns=["subject_id", "timepoint", "replicate", "value"])


def behaviour_table(ids, groups, rng):
    """Simulate behaviour. Posture and zone shares each sum to at most 100 % of the time."""
    posture = {"control": [3, 3, 6, 2, 2], "test": [4, 3, 4, 2, 2]}
    zones = {"control": [1.5, 5, 4], "test": [3, 3, 4]}
    rows = []
    for sid, group in zip(ids, groups, strict=True):
        observed = int(rng.integers(560, 640))
        shares = dict(
            zip(
                ["standing", "sitting", "lying", "locomotion", "exploration"],
                rng.dirichlet(posture[group]),
                strict=True,
            )
        )
        shares |= dict(
            zip(["door_zone", "free_area", "person_zone"], rng.dirichlet(zones[group]), strict=True)
        )
        shares["panting"] = rng.beta(1, 4)
        shares["vocalization"] = rng.beta(1, 12) if rng.random() < 0.6 else 0.0
        rows += [(sid, k, "state", round(v * observed, 1), observed) for k, v in shares.items()]
        for event, mean in (("lip_licking", 4), ("yawning", 1)):
            rows.append((sid, event, "event", int(rng.poisson(mean)), observed))
    return pd.DataFrame(rows, columns=["subject_id", "behaviour", "kind", "amount", "observed_s"])


def main() -> None:
    """Write both example datasets."""
    rng = np.random.default_rng(SEED)

    folder = DATA / "synthetic_two_groups"
    folder.mkdir(parents=True, exist_ok=True)
    ids = [f"D{i:02d}" for i in range(1, 41)]
    groups = ["control"] * 20 + ["test"] * 20
    pd.DataFrame({"subject_id": ids, "group": groups}).to_csv(folder / "subjects.csv", index=False)
    shifts = [[0, 0.05, 0.05, 0]] * 20 + [[0, 0.4, 0.4, 0.35]] * 20
    timepoints = ["baseline", "1min", "2min", "3min"]
    repeated = repeated_table(ids, shifts, timepoints, 37.1, 0.3, 0.2, 0.08, rng)
    repeated.loc[5, "value"] = np.nan  # one unusable image, to show how it is handled
    repeated.to_csv(folder / "repeated.csv", index=False)
    behaviour_table(ids, groups, rng).to_csv(folder / "behaviour.csv", index=False)

    folder = DATA / "synthetic_within_subject"
    folder.mkdir(parents=True, exist_ok=True)
    ids = [f"D{i:02d}" for i in range(1, 16)]
    pd.DataFrame({"subject_id": ids, "group": "all"}).to_csv(folder / "subjects.csv", index=False)
    shifts = [[0, -0.4, -0.1]] * 15
    repeated = repeated_table(
        ids, shifts, ["baseline", "event", "recovery"], 4.0, 0.4, 0.2, 0.1, rng
    )
    repeated.to_csv(folder / "repeated.csv", index=False)


if __name__ == "__main__":
    main()
