import json
from pathlib import Path
import unittest

from pydantic import ValidationError
from catalogue import CATALOGUE, Catalogue, load_catalogue
from router import RouteRequest, route


class CatalogueTests(unittest.TestCase):
    def template(self):
        return load_catalogue(Path(__file__).parent/'config/catalogue.empirical.template.json')

    def test_unknown_values_abstain_and_remain_null(self):
        result=route(RouteRequest(prompt='Prueba'), self.template())
        self.assertEqual(result['status'],'abstained')
        self.assertTrue(all(c['cost'] is None and c['emissions'] is None and c['quality'] is None for c in result['candidates']))
        self.assertTrue(all(c['score'] is None for c in result['candidates']))
        self.assertEqual(result['weights'],[.34/(.34+.33),.33/(.34+.33),0])

    def test_empirical_values_need_sources_and_samples(self):
        raw=self.template().model_dump()
        raw['models'][0]['quality']['code']=.8
        with self.assertRaises(ValidationError): Catalogue.model_validate(raw)
        raw['models'][0]['evidence']['quality']={'kind':'observed','reference':'characterization-run-v1'}
        with self.assertRaises(ValidationError): Catalogue.model_validate(raw)
        raw['models'][0]['quality_samples']['code']=20
        self.assertEqual(Catalogue.model_validate(raw).models[0].quality['code'],.8)

    def test_empirical_rejects_synthetic_evidence(self):
        raw=CATALOGUE.model_dump();raw['mode']='empirical'
        with self.assertRaises(ValidationError): Catalogue.model_validate(raw)

    def test_unknown_active_emissions_excludes_but_disabled_does_not(self):
        raw=CATALOGUE.model_dump()
        for model in raw['models']: model['g_per_1k']=None;model['evidence']['emissions']={'kind':'unknown'}
        request=RouteRequest(prompt='Prueba',privacy='public',allow_remote=True)
        self.assertIsNone(route(request,Catalogue.model_validate(raw))['selected'])
        raw['active_criteria']=['quality','cost']
        result=route(request,Catalogue.model_validate(raw))
        self.assertIsNotNone(result['selected'])
        self.assertIsNone(result['selected']['normalized']['emissions'])
        self.assertEqual(result['weights'][2],0)

    def test_invalid_and_nonfinite_catalogues(self):
        for value in (-1,float('nan'),float('inf')):
            raw=CATALOGUE.model_dump();raw['models'][0]['eur_per_1k']=value
            with self.assertRaises(ValidationError): Catalogue.model_validate(raw)
        raw=CATALOGUE.model_dump();raw['models'][1]['id']=raw['models'][0]['id']
        with self.assertRaises(ValidationError): Catalogue.model_validate(raw)

    def test_digest_is_stable_and_changes_with_values(self):
        raw=CATALOGUE.model_dump()
        self.assertEqual(CATALOGUE.digest,Catalogue.model_validate_json(json.dumps(raw)).digest)
        raw['models'][0]['eur_per_1k']+=.001
        self.assertNotEqual(CATALOGUE.digest,Catalogue.model_validate(raw).digest)

    def test_decision_determinism_ignores_identifiers_and_dates(self):
        request=RouteRequest(prompt='Prueba determinista')
        results=[route(request) for _ in range(10)]
        self.assertEqual(len({r['id'] for r in results}),10)
        self.assertTrue(all(r['selected']==results[0]['selected'] and r['bounds']==results[0]['bounds'] for r in results))


if __name__=='__main__': unittest.main()
