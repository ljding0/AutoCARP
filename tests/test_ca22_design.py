"""Synthetic data only. No simulation, campaign access or scoring."""
import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation.ca22 import contract, development
from evaluation.unseen.design import ALL_TRACKS, designs


class DesignTests(unittest.TestCase):
    def test_scope(self):
        ids = {d['id'] for d in designs(ALL_TRACKS)}
        self.assertEqual(len(ids), 17)
        self.assertTrue(ids.isdisjoint(development.CASES))
        for key in development.CASES:
            with self.assertRaises(ValueError):
                contract.supplement(key)
        for key in ids:
            text = contract.supplement(key)
            self.assertEqual('role exactly' in text, key == 't2-equilibration-workflow')
            self.assertEqual('t0 = t[0]' in text, key in {
                't2-rate-adaptation', 'smoke-cell-rate', 't2-equilibration-workflow',
                't3-ohara-herg-block', 'ctrl-subthreshold-capture'})
            self.assertEqual('[10, 110]' in text, key in {
                'smoke-vclamp-pair', 't3-voltage-clamp-iv'})

    def test_protocol(self):
        events = [dict(attempt=dict(model='fixture-A', beats=5, bcl_ms=673, scale_X=x),
                       completed=True) for x in (1.0, 0.63)]
        def check(items):
            development.audit('dev22-exact-pair', complete=True, events=items,
                              new_outputs=['baseline', 'scaled'], answer={'status': 'completed'})
        check(events)
        for bad in [events[::-1], events[:1], events * 2]:
            with self.assertRaises(ValueError):
                check(bad)
        for change in [dict(model='fixture-B'), dict(bcl_ms=674), dict(beats=4),
                       dict(scale_X=1.0), dict(scale_X=True)]:
            with self.assertRaises(ValueError):
                check([events[0], dict(events[1], attempt=events[1]['attempt'] | change)])

    def test_block(self):
        evidence = dict(complete=True, events=['state_mismatch'], new_outputs=[],
                        answer=dict(status='blocked', simulation_executed=False))
        development.audit('dev22-blocked-transfer', **evidence)
        for change in [dict(complete=False), dict(events=[]), dict(new_outputs=['state.sv']),
                       dict(answer=dict(status='blocked', simulation_executed=0)),
                       dict(events=['state_mismatch', {'attempt': 'fallback', 'completed': False}])]:
            with self.assertRaises(ValueError):
                development.audit('dev22-blocked-transfer', **(evidence | change))

    def test_missing_pdf_fails_before_admission(self):
        with patch.dict(sys.modules, {'pypdf': None}), self.assertRaises(ImportError):
            contract.pdf_preflight()


@unittest.skipUnless(importlib.util.find_spec('numpy'), 'requires supervisor dependencies')
class SupervisorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def header(self, prefix, **fields):
        lines = ['0']
        for name, data in fields.items():
            leaf = f'{prefix}.{name}.bin'
            (self.root / leaf).write_bytes(struct.pack(f'<{len(data)}d', *data))
            lines.append(f'{leaf} 0 8 {len(data)}')
        path = self.root / f'{prefix}_header.txt'
        path.write_text('\n'.join(lines))
        return path

    def test_offset_and_partial_tail(self):
        from evaluation.unseen.oracle import cell_metrics, calcium_metrics
        h = self.header('paced', t=list(range(7, 17)), Vm=[-80, 55, -80, -80, -80, 20, -80, -80, 90, 95],
                        Cai=[1, 8, 2, 1, 1, 5, 2, 1, 50, 80])
        m = cell_metrics(h, 4)
        self.assertEqual(m['complete_beats'], 2)
        self.assertEqual(m['last_peak_vm_mv'], 20)
        self.assertEqual(m['last_two_peak_difference_mv'], 35)
        self.assertAlmostEqual(m['last_apd90_ms'], 1.4)
        self.assertEqual(calcium_metrics(h, 4)['last_peak_cai_um'], 5)
        self.assertEqual(calcium_metrics(h, 4)['last_two_peak_difference_cai_um'], 3)

    def test_clamp_prefix_and_endpoints(self):
        from evaluation.unseen.verify import _clamp_header
        from evaluation.unseen.oracle import voltage_clamp_metrics
        fields = dict(t=[9, 10, 40, 110, 111], Vm=[0]*5, Iion=[-80, -4, -2, -3, -90])
        h = self.header('pulse_trace', **fields)
        (self.root / 'ionic_trace_header.txt').write_text('INa\nIKr\n')
        self.assertEqual(_clamp_header(self.root), h)
        m = voltage_clamp_metrics(h, 10, 100)
        self.assertEqual(m['peak_inward_iion_ua_per_cm2'], -4)
        self.assertEqual(m['end_clamp_iion_ua_per_cm2'], -3)
        self.header('extra', **fields)
        with self.assertRaises(ValueError):
            _clamp_header(self.root)

    def test_pacing_prefix_matches_frozen_lookup(self):
        from evaluation.unseen.verify import _find_one
        h = self.header('pulse_trace', t=[0, 1], Vm=[0, 1])
        with self.assertRaises(ValueError):
            _find_one(self.root, '*_header.txt', '_trace_header.txt')
        good = h.rename(self.root / 'paced_header.txt')
        self.assertEqual(_find_one(self.root, '*_header.txt', '_trace_header.txt'), good)
        self.assertIn('does not end in _trace', contract.supplement('t3-ohara-herg-block'))

    def test_report_layout(self):
        items = [dict(role='figure', path=f'figures/{i}.png') for i in range(3)]
        for name in ['answer.json', 'report-spec.json', 'snapshot.json', 'report/report.pdf',
                     'figure.png', 'figure.csv', *(a['path'] for a in items)]:
            p = self.root / name
            p.parent.mkdir(exist_ok=True)
            p.touch()
        contract.workflow_paths(self.root, items)
        for bad in [items[1], dict(items[0], role='plot'), dict(items[0], path='figure.png'),
                    dict(items[0], path='figures/../figure.png')]:
            with self.assertRaises(ValueError):
                contract.workflow_paths(self.root, [bad, *items[1:]])
        (self.root / 'figures').rename(self.root / 'elsewhere')
        (self.root / 'figures').symlink_to('elsewhere')
        with self.assertRaises(ValueError):
            contract.workflow_paths(self.root, items)
        (self.root / 'figures').unlink()
        (self.root / 'elsewhere').rename(self.root / 'figures')
        (self.root / 'figure.csv').rename(self.root / 'figures/figure.csv')
        with self.assertRaises(FileNotFoundError):
            contract.workflow_paths(self.root, items)

    def test_pdf(self):
        import pypdf
        if pypdf.__version__ != '6.14.2':
            with self.assertRaisesRegex(RuntimeError, 'unexpected supervisor pypdf'):
                contract.pdf_preflight()
            self.skipTest('positive extraction requires the pinned supervisor pypdf')
        contract.pdf_preflight()
        with patch.object(pypdf, '__version__', '0'), self.assertRaises(RuntimeError):
            contract.pdf_preflight()
        with patch.object(pypdf.PageObject, 'extract_text', return_value=''), self.assertRaises(RuntimeError):
            contract.pdf_preflight()
