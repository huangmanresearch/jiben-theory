"""Offline release transitions. No network or publication."""
import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import make_receipt
import sync

class Transition(unittest.TestCase):
    def test_all_libraries(self):
        for work,prev in zip(sync.works,json.loads(Path('releases.json').read_text())['works']):
            with self.subTest(repo=work[0]):
                self.transition(work,prev)

    def transition(self,work,prev):
        repo,pid,parent,*_ = work
        raw = b'fixture'
        name = pid+'_test.txt'
        sha = hashlib.sha256(raw).hexdigest()
        md5 = hashlib.md5(raw).hexdigest()
        tag = 'v2099.1.0'
        doi = '10.5281/zenodo.99999999999999'
        concept = '10.5281/zenodo.'+parent
        title = 'Test'
        date = '2099-01-01'
        version = '2099.1.0'
        z = dict(id=99999999999999,doi=doi,conceptdoi=concept,state='done',
                 metadata=dict(title=title,version=version,publication_date=date,access_right='open',
                               creators=[dict(name='Huang, Man')],license=dict(id='cc-by-4.0')),
                 files=[dict(key=name,size=len(raw),checksum='md5:'+md5)])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/name).write_bytes(raw)
            (d/'SHA256SUMS').write_text(sha+'  '+name+'\n')
            receipt=make_receipt.receipt(z,d)
        asset=dict(label=name,size=len(raw),digest='sha256:'+sha,
                   browser_download_url=sync.base+repo+'/releases/download/'+tag+'/'+name)
        release=dict(tag_name=tag,draft=False,prerelease=False,assets=[asset],
                     html_url=sync.base+repo+'/releases/tag/'+tag,
                     body=f'**{version}** [version](https://doi.org/{doi}) [all](https://doi.org/{concept})')
        entry=dict(path='editions/'+tag+'/zenodo.json',mode='100644',size=400,sha='test')
        def run(old, has_receipt=True, data=raw, status=b'403',audit=False):
            calls=[json.dumps(release),json.dumps(dict(sha='head'))]
            if old==prev:
                calls.append(json.dumps(dict(tree=[entry] if has_receipt else [],truncated=False)))
                if has_receipt:
                    calls.append(json.dumps(dict(content=base64.b64encode(json.dumps(receipt).encode()).decode())))
            if not has_receipt or audit=='direct':
                calls.append(json.dumps(z).encode()+b'\n'+status)
            with patch.object(sync,'registry',return_value=(version,title,date)), \
                 patch.object(sync.subprocess,'check_output',side_effect=calls) as gh, \
                 patch.object(sync,'get',return_value=data) as download:
                result=sync.collect(work,old,audit)
                self.assertEqual(gh.call_count,len(calls))
                if old==prev:
                    download.assert_called_once_with(asset['browser_download_url'])
                else:
                    download.assert_not_called()
                return result
        new=run(prev)
        self.assertEqual(new['version_doi'],doi)
        self.assertEqual(run(prev,False,status=b'200'),new)
        self.assertEqual(run(new),new)
        for status in [b'403',b'429']:
            self.assertEqual(run(new,status=status,audit='direct'),new)
            with self.assertRaises(ValueError):
                run(prev,False,status=status)
        with self.assertRaises(ValueError):
            run(prev,data=b'corrupt')
        receipt['conceptdoi']='wrong'
        with self.assertRaises(ValueError):
            run(prev)
        records=json.loads(Path('releases.json').read_text())['works']
        records[sync.works.index(work)]=new
        for content in sync.render(records).values():
            self.assertIn(doi,content)

if __name__=='__main__':
    unittest.main()
