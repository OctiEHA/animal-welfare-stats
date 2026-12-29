# Specification: `src/welfare_stats/behaviour.py`

Four small functions and one check in `load_study`. The tests in `tests/test_behaviour.py` are the
exact definition. None of the functions changes its input.

The three `find_*` functions return a table with the columns `subject_id`, `field`, `issue`, the
same as `quality.check_study`. The table keeps these columns when it is empty.

| # | Function | Returns one row for each | `field` | `issue` contains |
|---|---|---|---|---|
| 1 | `find_missing_rows(behaviour, subject_ids)` | animal and behaviour pair with no row | behaviour | `missing row` |
| 2 | `find_invalid_rows(behaviour)` | row with a negative or empty `amount`, or an `observed_s` that is empty or not above 0 | behaviour | `invalid` |
| 3 | `find_over_budget(behaviour, exclusive_sets, tolerance=1.0)` | animal and set whose states add up to more than 100 % + `tolerance` | name of the set | `over budget` |
| 4 | `count_showing(table, groups)` | behaviour | – | – |

`count_showing` receives the normalised table (`behaviour`, `group`, `value`). It returns
`behaviour` and one column `n_shown_<group>` per group: the number of animals with a value above 0.

## Why each one exists

1. If a coder only writes what happened, animals with zero events have no row. They leave the test
   without a message, and the comparison is made only among animals that show the behaviour.
2. A negative duration is analysed today as if it were real, and an empty one removes the animal.
3. States that exclude each other share one time budget. A sum above 100 % is a coding or export
   error. A sum below 100 % is allowed, because the animal can be out of view.
4. A median of 0 in both groups hides whether 2 or 9 of 20 animals show the behaviour.

## Connect them

1. `quality.check_study`: add the rows of functions 1 to 3 when there is a behaviour table.
2. `quality.BLOCKING`: add the three texts of the `issue` column.
3. `cli.run`: merge `count_showing` into the behaviour results, on `behaviour`.
4. Configuration: declare the sets. Without this section, function 3 is not called.

   ```toml
   [behaviour.exclusive]
   posture = ["standing", "sitting", "lying", "locomotion", "exploration"]
   zone = ["door_zone", "free_area", "person_zone"]
   ```

5. `data.load_study`: raise `ValueError` with the ID if an excluded animal is not in the subjects
   table. Check it **before** the exclusion is applied.
