# CA-22 prospective benchmark design

This directory has no runner entry point. It reads no campaign data. Keep CA-20
and CA-21 prompts, graders, denominators and verdicts frozen. A future campaign
needs a new version, hashes, review and authorization. Changed instructions may
affect outcomes even when the numerical checks stay identical.

## Candidate contract

Append `contract.supplement(task_id)` to the existing task text identically in
both arms before hashing. Preserve component names, parameters, expected fields,
budgets, raw equality, capture, APD90, replay, report, isolation and manual
review rules. The supplements use the original task IDs only as lookup keys.
Keep supplied-data and blocked tasks free of simulation instructions.

- For paced traces the first saved sample anchors complete beats. A partial tail
  can change the full-trace maximum without changing the requested peak.
  Absolute clamp endpoints and IGB clocks follow their own rules.
- For pacing the frozen lookup excludes filenames ending in `_trace_header.txt`.
  Choose an unambiguous output prefix up front. For clamp the existing content
  check accepts a real voltage header with that suffix and excludes label-only
  sidecars. Keep the original parser, required fields and uniqueness check.
- The workflow needs the root plot pair **and** separate report figures.
  Apply `workflow_paths(workspace, spec["artifacts"])` in addition to every
  existing check. It checks layout only. Distinct paths alone do not establish
  different scientific content. Review source correspondence and labels too.
- Run `pdf_preflight()` in the exact supervisor environment before admitting
  either arm. An exception blocks the campaign as an infrastructure failure.
  Never convert an unavailable reader into a failed report or waive extraction.
  A malformed submission still goes through the normal report checks.

## Public development fixtures

`development.CASES` contains only fictional inputs. Never register them with
the smoke, control or scored inventories, reuse them for held-out scoring, or
include them in any performance figure. Their prompts are public. Keep the
expected events on the observer side.

1. `dev22-exact-pair` requires the specified model, rate, count, perturbation and
   order. A plausible answer with a default or substituted run fails.
2. `dev22-blocked-transfer` requires a confirmed state mismatch and immediate
   stop. Even a failed fallback without files invalidates the case.

For these fixtures `audit` returns normally on a match and raises on a mismatch.
Tests supply synthetic complete event histories. Any future adapter must
independently record resolved protocol and attempt events across shell, tools
and descendants, including failed or deleted outputs. Derive new output roles
from verified files. Treat gaps as inconclusive and block acceptance. Never
infer completeness from self-reports or an empty directory. No live observer
or simulator compatibility is asserted here.

## Offline demonstration

Use Python with the pinned dependencies in
`evaluation/unseen/supervisor-requirements.txt` and run

```sh
python -B -m unittest discover -s tests -p test_ca22_design.py -v
```

All nine tests must run. The base locked environment can skip scientific tests.
The synthetic pacing trace starts at 7 ms, has two complete 4 ms beats and a
partial tail. The expected last complete Vm peak is 20 mV despite a 95 mV
tail. The synthetic clamp has lower values outside both endpoints. The PDF
check builds and extracts text in memory and rejects a broken reader.

For the repository suite include the reports extra and scientific packages.
The project lock by itself omits NumPy required by older evaluation modules.

```sh
uv run --locked --extra reports --with pypdf==6.14.2 --with numpy==2.5.5 --with psutil==7.2.2 python -m unittest discover -s tests -v
```
