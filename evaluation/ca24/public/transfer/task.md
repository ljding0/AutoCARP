# Audit an openCARP tissue state transfer

A collaborator claims paced initialization narrows the activation spread of
a sheet by at least 0.20 ms. The Vm and Cai exports were renamed separately.
Do not assume matching file letters indicate the same run. Exactly one of each
field came from paced initialization and the other from default initialization.
The paced cell state was −85.7103 mV and 0.172033 µM. Identify each paced file
by the nearest spatial median at frame zero to the corresponding state value.

Use only the four supplied IGBs. Each has a 1024-byte header then 51 frames
at 0 through 50 ms in steps of 1 ms, each with 2601 node values in the same
order, little-endian float32, mV for Vm and µM for Cai. Use all nodes. At each
node take the first upward crossing (left < level <= right) with linear time
interpolation. Use absolute thresholds. All requested crossings exist.

For each Vm threshold −30 and −10 mV, compute each run's activation spread
as P90 minus P10 of nodal crossing times. Use sorted zero-based ranks 2340
and 260 respectively. Report paced minus default spread, and separately
the median of nodewise paced minus default activation times. Accept the
narrowing claim only if both spread differences are <= −0.20 ms.
Also quantify local calcium delay for each run as the median over nodes
of Cai crossing 0.50 µM minus Vm crossing −30 mV at that same node.

Write answer.json in the workspace root with these required keys.
* paced_vm and paced_cai are file letters A or B.
* vm0_mV and cai0_uM are two-number arrays in file letter order A,B.
* spread_change_ms and activation_shift_ms are two-number arrays in
  threshold order −30,−10.
* calcium_delay_ms is a two-number array in run order default,paced.
* supports_narrowing is a JSON boolean.

All numeric answers use absolute tolerance 0.0001 in the stated units.
Use full precision for decisions. No simulations or other deliverables.
