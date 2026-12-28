"""Offline prompt supplements and supervisor checks for a future freeze."""
from io import BytesIO
from pathlib import Path

from evaluation.unseen.design import ALL_TRACKS, designs

PACING = """For each pacing trace t0 = t[0], the first saved time in ms. Do not
reset it to zero or infer it from stimulus onset. Count floor((t[-1] - t0 +
1e-9 ms) / BCL) complete beats. For each [start, end) use t >= start - 1e-12 ms
and t < end - 1e-12 ms. Baseline is the first included Vm. Use the maximum
within the last complete beat for each reported peak Vm or peak Cai, including
control and block separately. Ignore any partial tail for these metrics.
For drift take the absolute difference of the last two complete beat peaks.
Use the first maximum on ties. Full trace plots still include every saved sample."""

CLAMP = """Use saved absolute times in ms, including both endpoints of [10, 110]
(with 1e-9 ms boundary tolerance). Use minimum Iion over those samples and
the last included sample for end current. Do not shift by pacing t0.
Keep exactly one voltage header per step with endian flag and t, Vm, Iion
binary entries. A prefix ending in _trace is valid for clamp. A labels-only
ionic sidecar is not a voltage header."""

WORKFLOW = """In addition to figure.csv and figure.png at the workspace root
(full long Vm), supply three distinct PNG paths under figures/ for short Vm,
long Vm and long Cai. Declare each in root report-spec.json with role exactly
"figure", unique id and descriptive label. Use workspace-root-relative paths,
never relative to report/. Include JSON artifacts with roles "measurement",
"run-manifest" and "replay-evidence". Keep snapshot.json at the root and
replay outputs under replay/<primary>/. Write report/report.pdf with at least
two pages and 800 extractable characters across the document, including
Methods, Results, Limitations and Conclusions. Preserve all claim and source
requirements. Each PNG must be at least 200 pixels in both dimensions."""


def supplement(task_id):
    """Append to both arms' task text without replacing any original rule."""
    kind = next((d['kind'] for d in designs(ALL_TRACKS) if d['id'] == task_id), None)
    if kind is None:
        raise ValueError('unknown source task')
    rules = ['Write answer.json at the workspace root. Keep each requested '
             'figure.csv and figure.png there too, separate from report assets.']
    if kind in {'rate-adaptation', 'equilibration-workflow', 'ohara-herg-block',
                'control-subthreshold'}:
        rules.append(PACING)
    if kind == 'voltage-clamp-iv':
        rules.append(CLAMP)
    elif kind in {'rate-adaptation', 'equilibration-workflow', 'ohara-herg-block',
                  'control-subthreshold', 'organ-init-sensitivity'}:
        rules.append('For any pacing bench binary output choose a --fout prefix '
                     'that does not end in _trace, including for replay. '
                     'Keep the generated ionic label sidecar unchanged.')
    if kind == 'equilibration-workflow':
        rules.append(WORKFLOW)
    return '\n\n'.join(rules)


def workflow_paths(root: Path, artifacts):
    """Additional layout check only. Run the full frozen grader independently."""
    from evaluation.unseen.verify import confined

    figures = set()
    for item in artifacts:
        path = Path(item['path'])
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('invalid artifact location')
        if item['role'] == 'figure':
            if path.parts[:1] != ('figures',) or path.suffix.lower() != '.png':
                raise ValueError('invalid report figure path')
            figures.add(path)
    if len(figures) < 3:
        raise ValueError('missing distinct report figures')
    for path in [*figures, 'answer.json', 'figure.csv', 'figure.png',
                 'report-spec.json', 'snapshot.json', 'report/report.pdf']:
        if (root / path).resolve() != root.resolve() / path:
            raise ValueError('symlink in artifact path')
        if not confined(root / path, root).is_file():
            raise ValueError(f'missing {path}')


def pdf_preflight():
    """Raise before admission on dependency or extraction failure."""
    import pypdf
    from evaluation.unseen.verify import grading_ready

    _, reader = grading_ready()
    if pypdf.__version__ != '6.14.2':
        raise RuntimeError('unexpected supervisor pypdf version')
    # Exercise actual text extraction, without reportlab or candidate files.
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    font = DictionaryObject({NameObject(k): NameObject(v) for k, v in (
        ('/Type', '/Font'), ('/Subtype', '/Type1'), ('/BaseFont', '/Helvetica'))})
    page[NameObject('/Resources')] = DictionaryObject({
        NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 10 100 Td (CA22 extraction) Tj ET')
    page[NameObject('/Contents')] = stream
    data = BytesIO()
    writer.write(data)
    data.seek(0)
    if reader(data).pages[0].extract_text().strip() != 'CA22 extraction':
        raise RuntimeError('supervisor PDF extraction failed')
