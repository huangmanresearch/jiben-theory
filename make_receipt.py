"""Create a public, minimal receipt from the already verified public record JSON."""
import hashlib
import json
from pathlib import Path
import sys
from version_policy import check_edition

def receipt(z, directory):
    m = z['metadata']
    if z['state']!='done' or m['access_right']!='open' or m['license']['id']!='cc-by-4.0':
        raise ValueError('Expected a public CC BY 4.0 edition')
    if z['doi']!='10.5281/zenodo.'+str(z['id']) or not z['files']:
        raise ValueError('Missing DOI or files')
    sums = {}
    for line in (directory/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ',1)
        sums[name] = digest
    if len(sums)!=len(z['files']) or set(sums)!={f['key'] for f in z['files']}:
        raise ValueError('Archive and local inventory differ')
    files = []
    for f in z['files']:
        name = f['key']
        if name!=Path(name).name or (directory/name).is_symlink():
            raise ValueError('Unexpected path')
        data = (directory/name).read_bytes()
        if (len(data)!=f['size'] or 'md5:'+hashlib.md5(data).hexdigest()!=f['checksum']
                or hashlib.sha256(data).hexdigest()!=sums[name]):
            raise ValueError(name)
        files.append({k:f[k] for k in ['key','size','checksum']})
    public = {k:m[k] for k in ['title','version','publication_date','access_right']}
    public.update(license={'id':m['license']['id']},creators=[{'name':c['name']} for c in m['creators']])
    return {k:z[k] for k in ['id','doi','conceptdoi','state']} | dict(metadata=public,files=files)

if __name__=='__main__':
    folder = Path(sys.argv[2])
    result = receipt(json.loads(Path(sys.argv[1]).read_text()),folder)
    m = result['metadata']
    check_edition(m['version'],folder.name,m['publication_date'],[x['key'] for x in result['files']])
    with (folder/'zenodo.json').open('x') as f:
        print(json.dumps(result,ensure_ascii=False,indent=2),file=f)
