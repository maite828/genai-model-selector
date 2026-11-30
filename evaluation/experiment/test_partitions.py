import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('partition_materials',Path(__file__).with_name('partitions.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def dataset():
    result={}
    for split,n in [('P1',20),('P2',5),('P3',15)]:
        cs=[]
        for family,prefix in m.FAMILIES.items():
            for i in range(1,n+1):
                key=f'{split}-{prefix}{i:02}'
                c=dict(id=key,task=family,semantic_group='group-'+key,prompt='Fixture '+key,privacy='public',allow_remote=False,public_synthetic=True,expected_points=['one','two','three'],critical_errors=['wrong'],format_checks=['format'])
                if family=='code':c['code_tests']={'preserve_inputs':True,'fixtures':[{'args':[],'expected':0} for _ in range(6)]}
                cs.append(c)
        result[split]={'split':split,'cases':cs}
    return result

class PartitionBoundaryTests(unittest.TestCase):
    def test_cross_split_reuse_rejected_even_with_case_or_punctuation_changes(self):
        for field in ('prompt','semantic_group'):
            d=dataset();d['P3']['cases'][0][field]=d['P1']['cases'][0][field].upper()+'!'
            with self.assertRaises(ValueError):m.validate(d)

    def test_unbalanced_or_development_reused_material_rejected(self):
        d=dataset();d['P2']['cases'].pop()
        with self.assertRaises(ValueError):m.validate(d)
        d=dataset()
        with self.assertRaises(ValueError):m.validate(d,['FIXTURE p3-k01!'])

    def test_p3_cannot_be_exported_and_p2_exports_no_reference(self):
        d=dataset()
        with self.assertRaises(ValueError):m.prompt_rows(d['P3'])
        for c in d['P2']['cases']:c['expected_json']={'secret_reference':123}
        rows=m.prompt_rows(d['P2'])
        self.assertEqual(len(rows),25)
        self.assertTrue(all(set(r)=={'case_id','prompt','task','privacy','allow_remote','expected_format','output_tokens'} for r in rows))

    def test_operational_selection_does_not_depend_on_order_or_scores(self):
        d=dataset()['P3'];ids=m.p3_operational_ids(d)
        d['cases'].reverse()
        for c in d['cases']:c['observed_score']=999
        self.assertEqual(m.p3_operational_ids(d),ids)
        self.assertEqual(len(set(ids)),10)
        self.assertEqual({i[-2:] for i in ids},{'01','02'})

    def test_cluster_registry_rejects_cross_split_variants_not_just_exact_prompts(self):
        d=dataset();registry={'cases':[{'case_id':c['id'],'partition':split,'cluster_id':c['id']} for split,v in d.items() for c in v['cases']]}
        self.assertEqual(m.validate_clusters(d,registry)['cluster_count'],200)
        registry['cases'][-1]['cluster_id']=registry['cases'][0]['cluster_id']
        with self.assertRaises(ValueError):m.validate_clusters(d,registry)
        registry['cases'].pop()
        with self.assertRaises(ValueError):m.validate_clusters(d,registry)

    def test_variants_within_same_partition_are_explicitly_not_independent_cases(self):
        d=dataset();registry={'cases':[{'case_id':c['id'],'partition':split,'cluster_id':c['id']} for split,v in d.items() for c in v['cases']]}
        registry['cases'][1]['cluster_id']=registry['cases'][0]['cluster_id']
        r=m.validate_clusters(d,registry)
        self.assertEqual(r['cluster_count'],199)
        self.assertFalse(r['semantic_independence_validated'])

    def test_snapshot_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'p3.cases.json').write_text('original')
            (p/'commitment.json').write_text(json.dumps({'file_sha256':{'p3.cases.json':m.sha(p/'p3.cases.json')}}))
            self.assertTrue(m.verify_snapshot(p))
            (p/'p3.cases.json').write_text('changed')
            with self.assertRaises(ValueError):m.verify_snapshot(p)

if __name__=='__main__':unittest.main()
