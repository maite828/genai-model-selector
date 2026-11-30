import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from evaluation.experiment import method

class MethodEvidenceTests(unittest.TestCase):
    def fixture(self,root):
        h=root/'evaluation/experiment';h.mkdir(parents=True)
        config=json.loads(method.cfg.CONFIG.read_text());(h/'local-protocol.json').write_text(json.dumps(config));(h/'METHOD.md').write_text('Synthetic test method, not human approval.')
        (root/'check.json').write_text('{"fixture":true}')
        return config
    def test_record_requires_evidence_hashes_and_never_attributes_human_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=self.fixture(root)
            with patch.object(method,'FILES',{'check':'check.json'}),patch.object(method,'validate_evidence',return_value={'synthetic':True}):
                path=root/'record.json';method.create_record(path,root)
                verified=method.verify_record(path,config,root)
                self.assertEqual(verified['provenance'],'objective_checks_and_disclosed_AI_review')
                self.assertEqual(verified['human_scores_created'],0)
                (root/'check.json').write_text('changed')
                with self.assertRaises(ValueError):method.verify_record(path,config,root)
    def test_personal_review_or_academic_approval_cannot_be_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);config=self.fixture(root)
            with patch.object(method,'FILES',{'check':'check.json'}),patch.object(method,'validate_evidence',return_value={'synthetic':True}):
                path=root/'record.json';record=method.create_record(path,root)
                for field,value in [('human_reviews',2),('academic_approval_claimed',True)]:
                    bad=copy.deepcopy(record);bad[field]=value;path.write_text(json.dumps(bad))
                    with self.assertRaises(ValueError):method.verify_record(path,config,root)

if __name__=='__main__':unittest.main()
