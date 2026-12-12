# Tests

```
.[11:44:02] tests (a dot per test passed): tests: still running, 3m00s elapsed, 0s past the estimate
..................................[11:50:02] tests (a dot per test passed): tests: still running, 9m00s elapsed, 6m00s past the estimate
.............                         [100%]
=============================== warnings summary ===============================
tests/test_analyse.py::test_analysis_runs_and_reads_every_hypothesis
  /home/daniel/placement-choice-study/placement_choice/model/fitting.py:221: RuntimeWarning: overflow encountered in exp
    pr = 1 / (1 + np.exp(-z))

tests/test_analyse.py::test_analysis_runs_and_reads_every_hypothesis
  /home/daniel/placement-choice-study/placement_choice/model/fitting.py:228: RuntimeWarning: overflow encountered in exp
    pr = 1 / (1 + np.exp(-(X @ beta)))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
48 passed, 2 warnings in 579.94s (0:09:39)
```
