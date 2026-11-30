import asyncio
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import anchored_judge as g


class ExplicitAnchorTests(unittest.TestCase):
    def row(self):return g.validation_cases()[0]
    def rating(self,row):return {'id':row['id'],'r':'ok','errors':[],
        'anchors':['correcto','ausente','incorrecto'],'checks':['cumple','cumple'],'cl':3,
        'why':{'cov':'Faltan dos anclajes correctos'}}

    def test_mentioned_false_or_absent_anchors_do_not_count_as_covered(self):
        row=self.row();v=self.rating(row)
        out=g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]
        self.assertEqual(out['scores']['cov'],1)
        self.assertEqual(out['verdict']['anchor_states'],['correcto','ausente','incorrecto'])

    def test_invalid_states_wrong_lengths_and_unknown_ids_rejected(self):
        row=self.row();v=self.rating(row)
        for key,value in [('anchors',['presente']*3),('anchors',['correcto']*2),('checks',['cumple']*3),('id','other')]:
            bad={**v,key:value}
            with self.assertRaises(ValueError):g.parse_batch(json.dumps({'rows':[bad]}),[row])

    def test_failed_new_gate_stops_before_credentials_and_provider(self):
        with patch.object(g.base,'load',return_value={}), \
             patch.object(g,'validation_result',return_value={'passed':False}), \
             patch.object(g.base,'read_key') as key,patch.object(g.base,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'validation failed'):asyncio.run(g.run('unused','P1'))
            key.assert_not_called();execute.assert_not_called()


if __name__=='__main__':unittest.main()
