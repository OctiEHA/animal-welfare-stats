"""Linear mixed model for repeated measures, used as a sensitivity analysis."""

import pandas as pd
import statsmodels.formula.api as smf


def fit_repeated_model(
    table: pd.DataFrame, groups: list[str], timepoints: list[str]
) -> tuple[pd.DataFrame, dict]:
    """Fit value ~ group * time with a random intercept per subject (REML).

    With one group the model is value ~ time. P-values are Wald z tests without a
    small-sample correction, so they are slightly optimistic when subjects are few.
    """
    data = table.assign(
        group=pd.Categorical(table["group"], groups),
        time=pd.Categorical(table["timepoint"], timepoints),
    )
    formula = "value ~ group * time" if len(groups) > 1 else "value ~ time"
    fit = smf.mixedlm(formula, data, groups="subject_id").fit(reml=True)

    terms = fit.fe_params.index
    ci = fit.conf_int().loc[terms]
    fixed = pd.DataFrame(
        {
            "term": terms,
            "estimate": fit.fe_params.to_numpy(),
            "se": fit.bse_fe.to_numpy(),
            "ci_low": ci[0].to_numpy(),
            "ci_high": ci[1].to_numpy(),
            "z": fit.tvalues[terms].to_numpy(),
            "p": fit.pvalues[terms].to_numpy(),
        }
    )
    info = {
        "formula": f"{formula} + (1 | subject)",
        "converged": bool(fit.converged),
        "n_observations": int(fit.nobs),
        "n_subjects": int(data["subject_id"].nunique()),
        "variance_subject": float(fit.cov_re.iloc[0, 0]),
        "variance_residual": float(fit.scale),
    }
    return fixed, info
