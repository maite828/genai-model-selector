from datetime import datetime,timezone
import json
from pathlib import Path
import tempfile
import unittest
from evaluation.energy.analyze import analyze
from test_energy import sample,encode


class ReanalysisTests(unittest.TestCase):
    def test_reanalysis_keeps_original_failed_report_and_explicit_partial_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);start=datetime(2026,1,1,tzinfo=timezone.utc).timestamp()
            original={'status':'failed','failure_type':'InvalidEnergyCapture','purpose':'synthetic test',
                      'phases':[{'kind':'generation_block','model':'synthetic','start_unix':start,'end_unix':start+2.5,'executions':[]}]}
            source=folder/'experiment.json';source.write_text(json.dumps(original));before=source.read_bytes()
            (folder/'powermetrics.plist').write_bytes(encode(*[sample(i) for i in range(120)]))
            path,result=analyze(folder)
            self.assertNotEqual(path,source);self.assertEqual(source.read_bytes(),before)
            self.assertEqual(result['original_controller_status'],'failed')
            self.assertEqual(result['capture']['samples'],120)
            self.assertEqual(result['phases'][0]['energy_window']['coverage_fraction'],0)
            self.assertIsNone(result['phases'][0]['energy_window']['energy_joules'])
            self.assertIsNone(result['electricity_cost_eur'])

    def test_incomplete_capture_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'experiment.json').write_text(json.dumps({'status':'failed','purpose':'synthetic test','phases':[]}))
            (folder/'powermetrics.plist').write_bytes(encode(sample()))
            with self.assertRaises(ValueError):analyze(folder)
            self.assertFalse(list(folder.glob('analysis-*.json')))
