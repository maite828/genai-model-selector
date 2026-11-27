import unittest
import csv
import json
from pathlib import Path
import tempfile
from code_checks import source
from review_assist import score, build


class ReviewTests(unittest.TestCase):
    def test_weighted_score_keeps_exact_fraction_and_partial_format_credit(self):
        result=score({'correction':2,'clarity':3,'anchors':[1,1,0],'format_checks':[1,0],'evidence':'Observed fixture failure.'})
        self.assertEqual(result['instrucciones_0_3'],2)
        self.assertEqual((result['Q_numerador'],result['Q_denominador']),(42,60))

    def test_invalid_scores_or_missing_evidence_cannot_be_exported(self):
        for change in ({'correction':4},{'anchors':[1,1]},{'format_checks':[1,2]},{'evidence':''}):
            annotation={'correction':3,'clarity':3,'anchors':[1,1,1],'format_checks':[1,1],'evidence':'Evidence'}
            annotation.update(change)
            with self.assertRaises(ValueError):score(annotation)

    def test_unsafe_source_is_rejected_without_execution(self):
        for text in ('import os\ndef f(x):\n return x','@danger()\ndef f(x):\n return x',
                     'def f(x):\n return x.__class__','def f(x):\n return open("file")'):
            with self.assertRaises(ValueError):source(text,'f')

    def test_arturo_export_is_attributed_to_ai_and_preserves_both_human_sheets(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);prepared=root/'prepared';prepared.mkdir()
            (prepared/'capture_manifest.json').write_text(json.dumps({'latest_review_snapshot':'review'}))
            material=prepared/'snapshot_material';material.mkdir()
            case={'id':'case1','task':'writing','prompt':'<script>not executable</script>',
                  'expected_points':['A','B','C'],'critical_errors':['Error']}
            (material/'cases.json').write_text(json.dumps({'cases':[case]}))
            (material/'RUBRIC.md').write_text('Original rubric')
            for person in ('Maite','Arturo'):
                folder=prepared/'review'/('evaluacion_'+person);folder.mkdir(parents=True)
                (folder/'puntuaciones.csv').write_text(person+' original unfilled sheet')
                (folder/'respuestas_anonimas.json').write_text(json.dumps([
                    {'response_id':'r1','case_id':'case1','status':'completed','truncated':False,'response':'Safe answer'},
                    {'response_id':'r2','case_id':'case1','status':'not_executed','truncated':False,'response':None}]))
            annotation={'correction':3,'clarity':3,'anchors':[1,1,1],'format_checks':[1,1],
                        'critical_indices':[],'priority':False,'evidence':'Observed evidence'}
            (prepared/'RESTRINGIDO_Arturo_IA_annotations.json').write_text(json.dumps({'human_validated':False,
                'provenance':{'prior_AI_review_used':True,'description':'Additional same-assistant pass, not independent.'},
                'annotations':{'r1':annotation}}))
            (prepared/'RESTRINGIDO_code_checks_test.json').write_text(json.dumps({'results':[]}))
            destination=root/'export'
            archive,report=build(prepared,destination,'Arturo')
            with (destination/'PROPUESTAS_IA_para_Arturo.csv').open(encoding='utf-8-sig',newline='') as stream:
                rows=list(csv.DictReader(stream))
            self.assertTrue(archive.exists())
            self.assertEqual(report['human_ratings_completed'],0)
            self.assertTrue(report['review_provenance']['prior_AI_review_used'])
            self.assertEqual(rows[0]['evaluador'],'IA_asistencia_Arturo')
            self.assertEqual(rows[0]['validacion_arturo'],'pendiente')
            self.assertEqual(rows[1]['Q_propuesta'],'')
            page=(destination/'INFORME_ARTURO_IA.html').read_text()
            self.assertNotIn('<script>not executable</script>',page)
            self.assertIn('Se probaron 0 funciones',page)
            for person in ('Maite','Arturo'):
                self.assertEqual((prepared/'review'/('evaluacion_'+person)/'puntuaciones.csv').read_text(),person+' original unfilled sheet')

    def test_cannot_export_under_an_unrecognized_identity(self):
        with self.assertRaises(ValueError):build(Path('/unused'),Path('/unused'),'Human validated')


if __name__=='__main__':unittest.main()
