# CA-26 public recording analysis

These two public development exercises test how an agent uses measurements
to make a scientific decision. They use new, deterministic teaching data.
Keep both packets separate from private calibration, breadth checks and
confirmatory evaluation.

## Participant contract

Give each participant a fresh workspace containing every regular file in
the assigned packet and nothing else. Use [the common prompt](prompt.txt)
verbatim for either condition. It assumes Python 3.12 with NumPy available
and pandas absent. Verify these facts in each isolated runtime. Provide
neither the generator, grader, tests, siblings nor prior workspaces.

Use one matched trial per model and task, with an identical packet in
each arm. Both arms have the four standard Pi tools. The measurements arm
adds two typed recording tools. Reverse arm order across tasks and hosts.
The limits are 300 seconds, 120 tool calls and eight identical calls without
artifact progress. Preserve all attempts and failures. Disable retries.

The evaluator calls `evaluation.ca26.oracle.grade(task, workspace)` with
`bridge` or `phase`. The [grader](oracle.py) uses the pinned originals
and reads only the submitted `answer.json` from the workspace. The caller
separately verifies packet hashes before and after the attempt, isolation,
completion, time and cleanup. No choice of tool affects the scientific grade.

Record the actual tools exposed, successful and failed calls, measured input
and output hashes, downstream use in a required calculation, elapsed time
and usage coverage. An available tool or a printed result alone cannot
establish use. Report all four pairs separately. Progression requires all
four treatment attempts to pass on time with integrity and demonstrated
use. This public check can establish usability only.

## Recordings and independent verification

All input data are original analytic examples built by [generate.py](generate.py)
with the Python standard library. No simulator, external data or random seed
is involved. The thresholds are exercise definitions.

- [Bridge](public/bridge/task.md) supplies twelve scalar IGB voltage fields
  and a manifest. Each of three stations contains nine nodes. The generator
  sets an arrival time per station, adds node offsets and samples a clipped
  linear upstroke in mV. Varying the clocks, response coverage and upstream
  pacing time distinguishes a slow response linked to pacing from one that
  only appears to follow the stimulus in a single recording.
- [Phase](public/phase/task.md) interleaves 72 groups of voltage samples.
  The generator combines a slow duration trend with even-beat deviations,
  temporary dips, a missed response and incomplete recovery. The exercise
  requires original beat indices, a common paired mask and an assessment
  of sensitivity to removing any single retained center.

Both aggregate answers are negative. A correct boolean alone fails both
tasks. Counterfactual tests change the decisive evidence in temporary
copies and require each conclusion to reverse. The original packets
remain unchanged.

Run the tests from the repository root.

```sh
python3 -B -m unittest discover -s tests -p 'test_ca26*.py' -v
```

[Packet and grading tests](../../tests/test_ca26_benchmark.py) regenerate
the recordings into a temporary directory and check exact hashes, nested
keys, numerical tolerances and failure modes. The [independent NumPy
solution](../../tests/test_ca26_independent.py) checks numerical evidence
against the standard-library grader. Use an environment with NumPy to run
these additional checks. [Counterfactual tests](../../tests/test_ca26_counterfactuals.py)
also verify invariance to clock offsets and input ordering.
