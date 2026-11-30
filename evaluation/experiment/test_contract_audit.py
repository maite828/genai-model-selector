import copy
import hashlib
import unittest
from evaluation.experiment.contract_audit import verify_packets


class ContractAuditProvenanceTests(unittest.TestCase):
    def inputs(self):
        text='def identity(x):\n    return x\n'
        cases={'case':{'id':'case','prompt':'Return x.'}}
        originals={'case-A':{'case_id':'case','result':{'response':text}}}
        fixtures={'case-A':{'fixtures_passed':6}}
        packets=[{'assignment_id':'case-A','response':text,
                  'response_sha256':hashlib.sha256(text.encode()).hexdigest(),
                  'case':cases['case'],'fixture_result':fixtures['case-A']}]
        return packets,cases,originals,fixtures

    def test_evidence_must_match_originals_not_just_internal_hash(self):
        args=self.inputs();verify_packets(*args)
        for key,value in [('response','Changed'),('response_sha256','0'*64),
                          ('case',{'id':'case','prompt':'Different contract'}),
                          ('fixture_result',{'fixtures_passed':7})]:
            bad=copy.deepcopy(args);bad[0][0][key]=value
            with self.assertRaises(ValueError):verify_packets(*bad)

    def test_missing_duplicate_and_unknown_identity_are_rejected(self):
        args=self.inputs()
        for replacement in ([],args[0]*2,[dict(args[0][0],assignment_id='unknown')]):
            with self.assertRaises(ValueError):verify_packets(replacement,*args[1:])


if __name__=='__main__':unittest.main()
