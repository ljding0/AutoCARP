# CA-30 end-to-end openCARP `bench` development pilot

These two public development tasks require running openCARP `bench`
simulations from scratch, retaining raw binary trace outputs, and submitting
a verified `answer.json`. No precomputed recordings are supplied in the
participant workspace.

## Participant contract

Give each participant a fresh workspace containing only the assigned task's
`task.md` (`public/pacing/task.md` or `public/contrast/task.md`). Use
[prompt.txt](prompt.txt) verbatim in both arms. Both arms expose `bench`
(via a supervisor-audited shim) alongside Python 3.12 and NumPy (pandas
absent, no network). The treatment arm (`measurements`) additionally exposes
the CA-30 `autocarp-mcp --pacing-only` `pace` tool backed by the same `bench`
executable.

The independent evaluator calls `evaluation.ca30.oracle.grade(task, workspace)`,
which verifies BOTH:

1. Raw `bench` binary outputs (`cell_header.txt`, `cell.t.bin`, `cell.Vm.bin`)
   in the required workspace subdirectories (`pacing/` for `pacing`;
   `control/` and `perturbed/` for `contrast`) against pinned reference traces
   in `references/` (endianness `0`, exact `t` grid within `1e-9`, and
   `max |Vm - Vm_ref| <= 1e-4 mV`), and
2. `answer.json` against the independent standard-library oracle (`0.001`
   tolerance, strict nested keys, optional top-level commentary allowed).

## Tasks and provenance

See [provenance.json](provenance.json) for pinned openCARP v20.0 commit,
`bench` binary digest, upstream tutorial references (`01_EP_single_cell/01_basic_bench`
and `01_EP_single_cell/12_parallel_single_cell`), exact commands, and
reference trace SHA-256 hashes.

Run the CA-30 tests from the repository root:

```sh
python3 -B -m unittest discover -s tests -p 'test_ca30*.py' -v
```
