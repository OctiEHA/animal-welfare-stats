# Analysis decisions

| # | Decision | Reason |
|---|---|---|
| 1 | The animal is the experimental unit. Replicates are averaged before any test. | Treating images of one animal as independent is pseudoreplication. |
| 2 | Raw data is never changed. Exclusions are written in the configuration with a reason. | Anyone can see and undo them. |
| 3 | Quality checks run first. Duplicates and unknown subjects stop the run. Unusual values are only flagged. | A script should not decide that an unusual animal is wrong. |
| 4 | Bonferroni for the pairs of timepoints. Benjamini-Hochberg for the behaviour panel. | The first is a small closed family within one outcome. The second is a parallel screening of many outcomes. |
| 5 | The test for two groups follows Shapiro-Wilk and Levene checks. Each row reports the test used. | It matches how the published study analysed temperature. Pre-testing has known limits, so the mixed model is reported as a sensitivity analysis. Using Welch for every t-test would be a simpler alternative. |
| 6 | Positive effect sizes always mean higher in the comparison group, or later in time. | One sign convention avoids contradictory tables. |
| 7 | Mixed model p-values are not used as the main result. | They are Wald z tests, which are slightly optimistic with few animals. |
| 8 | Benjamini-Hochberg is used although time shares depend on each other. | It is the common choice for a behaviour panel. Its guarantee is for independent or positively dependent tests, and shares of one time budget can be negatively dependent, so the corrected p-values are exploratory. |
| 9 | Every run stores input hashes and package versions. | A result can be traced to the exact files that produced it. |
| 10 | Every animal needs one row per behaviour, with 0 if it was not shown. A missing row stops the run. | Without the zeros, only animals that show the behaviour are compared. |
| 11 | An excluded ID that is not in the subjects table stops the run. | A typo would keep the animal in the analysis while the run record says it was excluded. |
