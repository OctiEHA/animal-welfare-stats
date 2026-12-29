# Specification: `src/welfare_stats/behaviour.py`

Two small functions and one check in `load_study`. The tests in `tests/test_behaviour.py` are the
exact definition. None of the functions changes its input.

| # | Function | Returns |
|---|---|---|
| 1 | `find_missing_rows(behaviour, subject_ids)` | One row for each animal and behaviour pair with no row. Columns: `subject_id`, `field` (the behaviour) and `issue` (contains `missing row`). The columns stay when the table is empty. |
| 2 | `count_showing(table, groups)` | One row per behaviour, with one column `n_shown_<group>` per group: the number of animals with a value above 0. |

## Why each one exists

1. If a coder only writes what happened, animals with zero events have no row. They leave the test
   without a message, and the comparison is made only among animals that show the behaviour.
2. A median of 0 in both groups hides whether 2 or 9 of 20 animals show the behaviour.

## Connect them

1. `quality.check_study`: add the rows of function 1 when there is a behaviour table.
2. `quality.BLOCKING`: add `missing row`.
3. `cli.run`: merge `count_showing` into the behaviour results, on `behaviour`.
4. `data.load_study`: raise `ValueError` with the ID if an excluded animal is not in the subjects
   table. Check it **before** the exclusion is applied.

## Not included yet

- Negative or empty durations and counts.
- Exclusive states that add up to more than 100 % of the observed time.
