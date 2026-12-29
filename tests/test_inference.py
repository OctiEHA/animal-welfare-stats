"""Statistics are checked against values that can be verified by hand or from first principles."""

import numpy as np
import pandas as pd
import pytest

from welfare_stats import inference


def test_effect_signs_are_positive_when_comparison_is_higher():
    high, low = np.array([4.0, 5.0, 6.0]), np.array([1.0, 2.0, 3.0])
    assert inference.rank_biserial(high, low) == 1
    assert inference.rank_biserial(low, high) == -1
    assert inference.cohens_d(high, low) == pytest.approx(3.0)  # difference 3, pooled SD 1


def test_paired_rank_biserial_by_hand():
    # Ranks of |d| are 1, 2, 3: (1 + 3 - 2) / 6
    assert inference.paired_rank_biserial(np.array([1.0, -2.0, 3.0])) == pytest.approx(1 / 3)
    assert inference.paired_rank_biserial(np.zeros(4)) == 0


def test_benjamini_hochberg_by_hand():
    adjusted = inference.adjust_fdr(pd.DataFrame({"p": [0.01, 0.04, 0.03, 0.20]}))["p_fdr"]
    assert adjusted.to_list() == pytest.approx([0.04, 0.16 / 3, 0.16 / 3, 0.20])


def test_zero_inflated_data_use_a_rank_test():
    zeros = np.zeros(20)
    some = np.r_[np.zeros(8), np.linspace(1, 20, 12)]
    assert inference.compare_groups(some, zeros)["test"] == "Mann-Whitney U"


def test_false_positive_rate_is_close_to_alpha():
    rng = np.random.default_rng(1)
    p = [inference.compare_groups(*rng.normal(size=(2, 20)))["p"] for _ in range(1000)]
    assert 0.03 < np.mean(np.array(p) < 0.05) < 0.07


def test_pairwise_correction_uses_the_number_of_pairs():
    rng = np.random.default_rng(2)
    times = ["a", "b", "c", "d"]
    table = pd.DataFrame(
        [(f"S{s}", "g", t, rng.normal()) for s in range(12) for t in times],
        columns=["subject_id", "group", "timepoint", "value"],
    )
    friedman, pairwise = inference.within_subjects(table, times)
    assert friedman["n"].item() == 12
    assert len(pairwise) == 6
    expected = np.minimum(1, pairwise["p"] * 6)
    assert np.allclose(pairwise["p_bonferroni"], expected)
