# Tests

```
.[16:42:34] tests (a dot per test passed): tests: still running, 1m00s elapsed, about 5m05s left (~16:47)
......................................................                  [100%]
=============================== warnings summary ===============================
tests/test_analyse.py::test_analysis_runs_and_reads_every_hypothesis
  /home/daniel/placement-choice-study/placement_choice/model/fitting.py:221: RuntimeWarning: overflow encountered in exp
    pr = 1 / (1 + np.exp(-z))

tests/test_analyse.py::test_analysis_runs_and_reads_every_hypothesis
  /home/daniel/placement-choice-study/placement_choice/model/fitting.py:228: RuntimeWarning: overflow encountered in exp
    pr = 1 / (1 + np.exp(-(X @ beta)))

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
55 passed, 2 warnings in 148.17s (0:02:28)
```
