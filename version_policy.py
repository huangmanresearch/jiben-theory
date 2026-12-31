"""Public release numbering. Internal manuscript revisions are independent."""
from datetime import date
import re

FIRST = (2027, 1, 0)
LEGACY = {
    'JBT-00001273': ('3.0.0', 'v3.0.0', '25796729'),
    'JBT-00001257': ('TCA6 v6.28', 'tca6-v6.28', '25796749'),
    'JBT-00001258': ('CORE R24', 'core-r24', '25796755'),
}

def check(ok, message):
    if not ok:
        raise ValueError(message)

def parse(version):
    check(re.fullmatch(r'[1-9][0-9]{3}\.[1-9][0-9]*\.(0|[1-9][0-9]*)', version),
          'Expected YYYY.N.P without prefixes or leading zeros')
    return tuple(map(int, version.split('.')))

def check_edition(version, tag, issued, names):
    year, _, patch = parse(version)
    publication = date.fromisoformat(issued)
    check(tag == 'v' + version, 'Git tag must be vYYYY.N.P')
    check(publication.year == year or (patch and publication.year > year),
          'Joint edition year must match publication year')
    check(names and all('_' + version + '_' in name for name in names),
          'Missing public version field in original attachment name')

def validate(previous, records):
    current = {r['id']:r for r in records}
    check(len(records)==3 and previous.keys()==current.keys()==LEGACY.keys(),
          'Expected three distinct works')
    changed = [k for k in current if current[k] != previous[k]]
    legacy = any(previous[k]['version']==LEGACY[k][0] for k in previous)
    if legacy:
        for k, (v, tag, record) in LEGACY.items():
            old = previous[k]
            check((old['version'],old['tag'],old['version_doi']) ==
                  (v,tag,'10.5281/zenodo.'+record), 'Unexpected pre-transition baseline')
    else:
        old_versions = {k:parse(x['version']) for k,x in previous.items()}
        bases = {v[:2] for v in old_versions.values()}
        check(len(bases)==1 and min(old_versions.values())>=FIRST, 'Inconsistent previous cycle')
    if not changed:
        return 'No edition change'
    check(len({x['version_doi'] for x in records})==3, 'Each work requires its own DOI')
    proposed = {}
    for k in changed:
        a,b = previous[k],current[k]
        check(all(a[f]==b[f] for f in ('concept_doi','repository')), 'Work identity changed')
        check(b['version_doi'] not in {x['version_doi'] for x in previous.values()}
              and b['date']>=a['date'], 'Reused DOI or date regression')
        check_edition(b['version'],b['tag'],b['date'],[f['name'] for f in b['files']])
        proposed[k] = parse(b['version'])
    if legacy:
        check(len(changed)==3 and set(proposed.values())=={FIRST},
              'First coordinated release requires all three works at 2027.1.0')
        return 'First joint edition 2027.1.0'
    if all(v[2] > 0 for v in proposed.values()):
        for k,v in proposed.items():
            y,n,p = old_versions[k]
            check(v==(y,n,p+1), 'Correction must increment only the affected patch by one')
        return 'Correction within the existing joint edition'
    check(len(changed)==3 and len(set(proposed.values()))==1, 'Incomplete or mixed joint release')
    y,n = next(iter(bases))
    new_y,new_n,p = next(iter(proposed.values()))
    check(p==0 and ((new_y==y and new_n==n+1) or (new_y>y and new_n==1)),
          'Joint release must advance one cycle or start a new year at 1.0')
    return 'Joint edition '+records[0]['version']

def check_citation(record, cff):
    for key, value in [('version',record['version']), ('doi',record['version_doi'])]:
        values = [line.split(':',1)[1].strip().strip('"').strip("'")
                  for line in cff.splitlines() if line.startswith(key+':')]
        check(values == [value], 'CITATION.cff mismatch: '+key)
