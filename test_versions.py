"""Offline policy tests. No repository or release writes."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
import version_policy as policy

def advance(before, version, targets=None, year=None):
    data = deepcopy(before)
    for i, (k,r) in enumerate(data.items()):
        if targets is not None and k not in targets:
            continue
        r.update(version=version, tag='v'+version, date=(year or version[:4])+'-06-01',
                 version_doi='test/'+str(i)+'/'+version,files=[dict(name=k+'_Test_'+version+'_ZH.md')])
    return data

def validate(a,b):
    return policy.validate(a,list(b.values()))

class Versions(unittest.TestCase):
    def setUp(self):
        self.old = {k:dict(id=k, version=v, tag=t, date='2026-12-30',
                    version_doi='10.5281/zenodo.'+d, concept_doi='test/'+k, repository=k)
                    for k,(v,t,d) in policy.LEGACY.items()}
        self.first=advance(self.old,'2027.1.0')
        self.core=['JBT-00001258']

    def test_current_index_and_legacy_noop(self):
        records=json.loads(Path('releases.json').read_text())['works']
        policy.validate({r['id']:r for r in records},records)
        validate(self.old,self.old)

    def test_joint_correction_rejoin_and_year_reset(self):
        validate(self.old,self.first)
        patch=advance(self.first,'2027.1.1',self.core)
        validate(self.first,patch)
        validate(patch,advance(patch,'2027.1.2',self.core,year='2028'))
        second=advance(patch,'2027.2.0')
        validate(patch,second)
        validate(second,advance(second,'2028.1.0'))

    def test_partial_mixed_skipped_or_wrong_year(self):
        for bad in [advance(self.old,'2027.1.0',self.core),advance(self.old,'2027.2.0'),
                    advance(self.first,'2027.1.1',self.core),advance(self.old,'2027.1.0',year='2026')]:
            self.assertRaises(ValueError,validate,self.old,bad)
        for v in ['2027.1.0','2027.1.2','2027.3.0','2028.2.0','2027.02.0','2027.2.1','R25']:
            self.assertRaises(ValueError,validate,self.first,advance(self.first,v,year='2028'))

    def test_citation(self):
        r=self.first[self.core[0]]
        cff=f"version: '2027.1.0'\ndoi: {r['version_doi']}\n"
        policy.check_citation(r,cff)
        for invalid in [cff.replace('2027.1.0','CORE R24'),cff.replace('doi:', 'missing:'),cff+cff]:
            self.assertRaises(ValueError,policy.check_citation,r,invalid)

    def test_wrong_identity_tag_attachment_and_doi(self):
        k=self.core[0]
        for key,value in [('concept_doi','other'),('tag','core-r25'),('files',[dict(name='old.md')]),
                          ('version_doi',self.old[k]['version_doi']),('version_doi',self.first['JBT-00001273']['version_doi'])]:
            bad=deepcopy(self.first)
            bad[k][key]=value
            self.assertRaises(ValueError,validate,self.old,bad)
