"""Hypothesis tests and effect sizes.

One sign convention everywhere: a positive effect means a higher value in the comparison
group (between groups) or at the later timepoint (within subjects).
"""

from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

ALPHA_ASSUMPTIONS = 0.05


def cohens_d(comparison: np.ndarray, reference: np.ndarray) -> float:
    """Return the mean difference divided by the pooled standard deviation."""
    n1, n2 = len(comparison), len(reference)
    pooled = ((n1 - 1) * np.var(comparison, ddof=1) + (n2 - 1) * np.var(reference, ddof=1)) / (
        n1 + n2 - 2
    )
    return float((np.mean(comparison) - np.mean(reference)) / np.sqrt(pooled))


def rank_biserial(comparison: np.ndarray, reference: np.ndarray) -> float:
    """Return the rank-biserial correlation of two independent samples, from -1 to 1."""
    u = stats.mannwhitneyu(comparison, reference).statistic
    return float(2 * u / (len(comparison) * len(reference)) - 1)


def paired_rank_biserial(difference: np.ndarray) -> float:
    """Return the matched-pairs rank-biserial correlation. Zero differences are dropped."""
    nonzero = difference[difference != 0]
    if len(nonzero) == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(nonzero))
    return float(np.sum(ranks * np.sign(nonzero)) / ranks.sum())


def looks_normal(sample: np.ndarray) -> bool:
    """Shapiro-Wilk check. A constant sample is not treated as normal."""
    return np.ptp(sample) > 0 and stats.shapiro(sample).pvalue > ALPHA_ASSUMPTIONS


def compare_groups(comparison: np.ndarray, reference: np.ndarray) -> dict:
    """Compare two independent groups with a test chosen from the assumption checks.

    Both groups normal: Student's t-test, or Welch's if Levene's test rejects equal variances.
    Otherwise: Mann-Whitney U.
    """
    comparison, reference = np.asarray(comparison, float), np.asarray(reference, float)
    if looks_normal(comparison) and looks_normal(reference):
        equal_var = stats.levene(comparison, reference).pvalue > ALPHA_ASSUMPTIONS
        result = stats.ttest_ind(comparison, reference, equal_var=equal_var)
        test, df = ("Student t" if equal_var else "Welch t"), float(result.df)
        effect, effect_type = cohens_d(comparison, reference), "d"
    else:
        result = stats.mannwhitneyu(comparison, reference)
        test, df = "Mann-Whitney U", np.nan
        effect, effect_type = rank_biserial(comparison, reference), "r"
    return {
        "test": test,
        "statistic": float(result.statistic),
        "df": df,
        "p": float(result.pvalue),
        "effect": effect,
        "effect_type": effect_type,
    }


def describe(values: pd.Series, suffix: str) -> dict:
    """Return n, mean, SD, median and quartiles of one group."""
    return {
        f"n_{suffix}": int(values.size),
        f"mean_{suffix}": values.mean(),
        f"sd_{suffix}": values.std(ddof=1),
        f"median_{suffix}": values.median(),
        f"q1_{suffix}": values.quantile(0.25),
        f"q3_{suffix}": values.quantile(0.75),
    }


def between_groups(table: pd.DataFrame, by: str, groups: list[str]) -> pd.DataFrame:
    """Compare two groups separately for each level of `by` (a timepoint or a behaviour)."""
    reference, comparison = groups
    rows = []
    for level, part in table.groupby(by, sort=False):
        ref = part.loc[part["group"] == reference, "value"].dropna()
        comp = part.loc[part["group"] == comparison, "value"].dropna()
        rows.append(
            {by: level, **describe(comp, comparison), **describe(ref, reference)}
            | compare_groups(comp, ref)
        )
    return pd.DataFrame(rows)


def adjust_fdr(results: pd.DataFrame) -> pd.DataFrame:
    """Add Benjamini-Hochberg p-values for outcomes that are screened in parallel."""
    return results.assign(p_fdr=multipletests(results["p"], method="fdr_bh")[1])


def within_subjects(
    table: pd.DataFrame, timepoints: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Test the change over time inside each group.

    Returns the Friedman tests and all pairwise Wilcoxon signed-rank tests, with Bonferroni
    correction over the pairs of one group. Only subjects measured at every timepoint are used.
    """
    omnibus, pairwise = [], []
    pairs = list(combinations(timepoints, 2))
    for group, part in table.groupby("group", sort=False):
        wide = part.pivot(index="subject_id", columns="timepoint", values="value")
        wide = wide[timepoints].dropna()
        if len(timepoints) > 2:
            result = stats.friedmanchisquare(*(wide[t] for t in timepoints))
            omnibus.append(
                {
                    "group": group,
                    "n": len(wide),
                    "chi2": result.statistic,
                    "df": len(timepoints) - 1,
                    "p": result.pvalue,
                }
            )
        for earlier, later in pairs:
            difference = (wide[later] - wide[earlier]).to_numpy()
            result = stats.wilcoxon(difference)
            pairwise.append(
                {
                    "group": group,
                    "from": earlier,
                    "to": later,
                    "n": len(difference),
                    "mean_change": difference.mean(),
                    "sd_change": difference.std(ddof=1),
                    "W": result.statistic,
                    "p": result.pvalue,
                    "p_bonferroni": min(1.0, result.pvalue * len(pairs)),
                    "effect_r": paired_rank_biserial(difference),
                }
            )
    return pd.DataFrame(omnibus), pd.DataFrame(pairwise)
