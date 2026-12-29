"""Values that can be checked by hand, for functions that had no such test."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from welfare_stats import data, inference, models


def test_student_t_by_hand():
    # Means 5 and 2, both variances 1: t = 3 / sqrt(1/3 + 1/3), df = 3 + 3 - 2
    result = inference.compare_groups([4, 5, 6], [1, 2, 3])
    assert result["test"] == "Student t"
    assert result["statistic"] == pytest.approx(3 / np.sqrt(2 / 3))
    assert result["df"] == 4


def test_friedman_and_wilcoxon_by_hand():
    # Five animals, all with a < b < c. Rank sums are 5, 10, 15:
    # chi2 = 12 / (5 * 3 * 4) * (25 + 100 + 225) - 3 * 5 * 4 = 10
    # All five differences are positive, so W = 0 and exact p = 2 / 2**5
    rows = [(f"S{i}", "g", t, 10 * k + (k + 1) * i) for i in range(5) for k, t in enumerate("abc")]
    table = pd.DataFrame(rows, columns=["subject_id", "group", "timepoint", "value"])
    friedman, pairwise = inference.within_subjects(table, ["a", "b", "c"])
    assert friedman["chi2"].item() == pytest.approx(10)
    assert (pairwise["W"] == 0).all()
    assert pairwise["p"].to_numpy() == pytest.approx(2 / 2**5)
    assert (pairwise["effect_r"] == 1).all()


def test_mixed_model_interaction_is_the_difference_between_mean_changes():
    # In a balanced design the group x time estimate has to equal this difference of means
    rng = np.random.default_rng(3)
    rows = []
    for group, change in (("control", 0.0), ("test", 1.0)):
        for i in range(10):
            level = rng.normal(37, 0.5)
            rows.append((f"{group}{i}", group, "pre", level + rng.normal(0, 0.1)))
            rows.append((f"{group}{i}", group, "post", level + change + rng.normal(0, 0.1)))
    table = pd.DataFrame(rows, columns=["subject_id", "group", "timepoint", "value"])
    means = table.groupby(["group", "timepoint"])["value"].mean()
    by_hand = (means["test", "post"] - means["test", "pre"]) - (
        means["control", "post"] - means["control", "pre"]
    )
    fixed, info = models.fit_repeated_model(table, ["control", "test"], ["pre", "post"])
    interaction = fixed.loc[fixed["term"].str.contains(":"), "estimate"].item()
    assert interaction == pytest.approx(by_hand, abs=1e-6)
    assert info["n_subjects"] == 20


def test_normalise_behaviour_by_hand():
    # 150 s of 600 s is 25 %. 5 events in 600 s is 0.5 per minute
    study = SimpleNamespace(
        subjects=pd.DataFrame({"subject_id": ["A"], "group": ["g"]}),
        behaviour=pd.DataFrame(
            {
                "subject_id": ["A", "A"],
                "behaviour": ["lying", "yawning"],
                "kind": ["state", "event"],
                "amount": [150, 5],
                "observed_s": [600, 600],
            }
        ),
    )
    assert data.normalise_behaviour(study)["value"].to_list() == pytest.approx([25, 0.5])
