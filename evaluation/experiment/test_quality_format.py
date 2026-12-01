import copy
import unittest
from evaluation.experiment.quality_format import objective_failures, preprocess
from evaluation.experiment import grade_records
import json


class ObjectiveFormatTests(unittest.TestCase):
    def packet(self,text='¿Cuándo es? El domingo.\n¿Dónde? En aula Verde.'):
        return {'response':text,'reference':{'format_checks':['Tres preguntas con sus respuestas','Máximo 45 palabras'],
            'expected_points':['Domingo','Aula Verde','Sin inscripción']},'preprocessing':{'known_format_checks':{'1':True}}}

    def test_two_complete_pairs_prove_three_pair_format_failed(self):
        facts=objective_failures(self.packet());self.assertEqual(facts['0']['passed'],False)
        self.assertEqual((facts['0']['observed'],facts['0']['required']),(2,3))

    def test_equal_counts_and_unrecognized_layout_are_not_certified(self):
        for text in ['¿Cuándo? Domingo.\n¿Dónde? Verde.\n¿Inscripción? No.',
                     '¿Cuándo? Domingo. ¿Dónde? Verde.', 'Cuándo: domingo\nDónde: Verde',
                     '> ¿Cuándo? Domingo.','¿Cuándo?\nEl domingo.', '¿Cuándo? Domingo.\nTexto adicional']:
            self.assertEqual(objective_failures(self.packet(text)),{})

    def test_only_exact_declared_instruction_is_checked(self):
        p=self.packet();p['reference']['format_checks'][0]='Tres preguntas o ejemplos'
        self.assertEqual(objective_failures(p),{})

    def test_raw_categories_and_original_packet_preserved_while_fixed_rubric_is_applied(self):
        packet=self.packet();original=copy.deepcopy(packet)
        rows,facts=preprocess([{'id':'synthetic','packet':packet}])
        raw={'rows':[dict(id='synthetic',r='ok',errors=[],anchors=['correcto','correcto','ausente'],
            checks=['cumple','cumple'],cl=3,why={'cov':'Falta inscripción'})]}
        assessment=grade_records.parse_batch(json.dumps(raw),rows)['synthetic']
        self.assertEqual(packet,original);self.assertEqual(assessment['source_verdict']['checks'],['cumple','cumple'])
        self.assertEqual(assessment['objective_format_overrides'],[0]);self.assertEqual(assessment['scores']['i'],2)
        self.assertEqual(assessment['derived_evidence']['checks'][0]['requirement'],'Tres preguntas con sus respuestas')
        self.assertEqual(facts['synthetic']['0']['rule'],'complete_qa_line_count-v1')


if __name__=='__main__':unittest.main()
