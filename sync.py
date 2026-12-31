"""Refresh the public catalog only after all three pairs agree."""
from pathlib import Path
import hashlib, json, re, subprocess, os, base64
from datetime import datetime, timezone
import version_policy

works = [
    ('jiben-concept-canon','JBT-00001273','25497179','Concept Canon','概念正典'),
    ('techcore-algebra-theorems','JBT-00001257','24926742','TechCore Algebra Theorem Library','科技核代数定理库'),
    ('jiben-core-unfolding','JBT-00001258','25061169','CORE','共同理论纲领'),
]
base = 'https://github.com/huangmanresearch/'
def get(url):
    # One metadata request per selected work. Leave rate-limited runs for later.
    return subprocess.check_output(['curl','-fsSL','--proto','=https','--max-time','90',url])
def require(ok, what):
    if not ok:
        raise ValueError(what)
def unchanged(work, previous, a, commit):
    repo,pid,parent,en,zh = work
    tag = a['tag_name']
    expected = previous.get('files', [])
    return bool(expected and previous['id']==pid and previous['repository']==base+repo and
        previous['concept_doi']=='10.5281/zenodo.'+parent and previous['tag']==tag and
        previous['commit']==commit and previous['release']==a['html_url'] and
        '**'+previous['version']+'**' in a['body'] and
        re.findall(r'https://doi.org/(10\.5281/zenodo\.\d+)',a['body'])[:2]==
        [previous['version_doi'],previous['concept_doi']] and
        sorted((x['label'],x['browser_download_url'],x['size'],x['digest']) for x in a['assets'])==
        sorted((x['name'],x['download'],x['bytes'],'sha256:'+x['sha256']) for x in expected))

def registry(doi, concept):
    def fetch(identifier):
        a = json.loads(get('https://api.datacite.org/dois/'+identifier))['data']['attributes']
        require(a['doi']==identifier and a['state']=='findable',identifier)
        return a

    def linked(a, relation, target):
        return any(x['relationType']==relation and x['relatedIdentifier']==target and
                   x['relatedIdentifierType']=='DOI' for x in a['relatedIdentifiers'])

    edition, series = fetch(doi), fetch(concept)
    require(linked(edition,'IsVersionOf',concept) and linked(series,'HasVersion',doi)
            and series['version']==edition['version'], 'DOI series or current edition mismatch')
    require(edition['url'] in ['https://zenodo.org/doi/'+doi,
            'https://zenodo.org/records/'+doi.split('.')[-1]], 'unexpected publisher URL')
    require(edition['creators'][0]['name']=='Huang, Man' and
            any(x.get('rightsIdentifier','').lower()=='cc-by-4.0' for x in edition['rightsList']),
            'author or license mismatch')
    return (edition['version'], edition['titles'][0]['title'],
            next(x['date'] for x in edition['dates'] if x['dateType']=='Issued'))

def zenodo_record(doi):
    # Only a version record. Do not follow redirects or retry access denials.
    url = 'https://zenodo.org/api/records/'+doi.split('.')[-1]
    raw = subprocess.check_output(['curl','-sS','--max-time','45','--proto','=https',
        '-A','JibenTheoryIndex/1.0 (+https://github.com/huangmanresearch/jiben-theory)',
        '-w','\\n%{http_code}',url])
    body, status = raw.rsplit(b'\n',1)
    print('Zenodo version metadata HTTP',status.decode(),flush=True)
    if status in (b'403',b'429'):
        return None
    require(status==b'200','Zenodo metadata unavailable')
    return json.loads(body)

def metadata(work, previous, a, commit, gh, same, audit):
    repo,pid,parent,en,zh = work
    links = re.findall(r'https://doi.org/(10\.5281/zenodo\.\d+)\)',a['body'])
    concept = '10.5281/zenodo.'+parent
    require(len(links)>=2 and links[1]==concept and links[0]!=concept, 'invalid release DOI pair')
    doi = links[0]
    version,title,date = registry(doi,concept)
    require('**'+version+'**' in a['body'], 'version mismatch')
    require(same or doi!=previous['version_doi'], 'changed release under existing DOI')
    z = None
    if not same:
        # New editions can include a public checksum receipt in the tagged tree.
        tree = gh('/git/trees/'+commit+'?recursive=1')
        require(not tree['truncated'], 'incomplete release tree')
        path = 'editions/'+a['tag_name']+'/zenodo.json'
        entry = next((x for x in tree['tree'] if x['path']==path),None)
        if entry:
            require(entry['mode']=='100644' and entry['size']<1000000, path)
            z = json.loads(base64.b64decode(gh('/git/blobs/'+entry['sha'])['content']))
            print(repo,'tagged Zenodo receipt, Zenodo requests 0',flush=True)
    if z is None and (not same or audit=='direct'):
        z = zenodo_record(doi)
    if z is None:
        require(same, 'No verified receipt for new edition. Keep previous snapshot.')
        require((previous['version'],previous['title'],previous['date'])==(version,title,date)
                and previous['author']=='Huang, Man' and previous['license']=='CC-BY-4.0',
                'indexed metadata differs from DOI registration')
        print(repo,'DataCite DOI pair + previously verified Zenodo checksums + live GitHub assets',flush=True)
        return None
    require(z['doi']==doi and (z['metadata']['version'],z['metadata']['title'],
            z['metadata']['publication_date'])==(version,title,date),'archive and DOI disagree')
    print(repo,'DOI pair and edition metadata match',flush=True)
    return z

def collect(work, previous, audit=False):
    repo,pid,parent,en,zh = work
    api = 'repos/huangmanresearch/'+repo
    def gh(path):
        return json.loads(subprocess.check_output(['gh','api',api+path]))
    a = gh('/releases/latest')
    tag = a['tag_name']
    require(not a['draft'] and not a['prerelease'] and re.fullmatch(r'[\w.-]+',tag),repo)
    commit = gh('/commits/'+tag)['sha']
    same = unchanged(work,previous,a,commit)
    if not audit and same:
        print(repo, tag, 'unchanged, Zenodo requests 0, files', len(previous['files']), flush=True)
        return previous
    z = metadata(work,previous,a,commit,gh,same,audit)
    if z is None:
        return previous
    m = z['metadata']
    doi = '10.5281/zenodo.'+str(z['id'])
    concept = '10.5281/zenodo.'+parent
    require(z['doi']==doi and z['conceptdoi']==concept and z['state']=='done' and m['access_right']=='open',doi)
    require(m['license']['id']=='cc-by-4.0' and m['creators'][0]['name']=='Huang, Man',doi)
    version = m['version']
    require(re.fullmatch(r'[\w .-]+',version) and '**'+version+'**' in a['body'] and
            re.findall(r'https://doi.org/(10.5281/zenodo\.\d+)',a['body'])[:2]==[doi,concept],repo)
    if previous:
        require(m['publication_date']>=previous['date'], 'date regression')
    files = {f['key']:f for f in z['files']}
    require(files and len(files)==len(z['files'])==len(a['assets']) and set(files)=={x['label'] for x in a['assets']},repo)
    assets = []
    for x in sorted(a['assets'],key=lambda x:x['label']):
        name = x['label']
        f = files[name]
        url = x['browser_download_url']
        require(url.startswith(base+repo+'/releases/download/'+tag+'/') and name.startswith(pid+'_'),name)
        require(f['size']==x['size'] and re.fullmatch('sha256:[0-9a-f]{64}',x['digest']),name)
        item = dict(name=name,download=url,bytes=f['size'],sha256=x['digest'][7:],md5=f['checksum'].removeprefix('md5:'))
        if same:
            require(item in previous['files'], 'archive file digest mismatch')
        if item not in previous.get('files',[]):
            data = get(url)
            require(len(data)==f['size'] and hashlib.sha256(data).hexdigest()==item['sha256'] and
                    hashlib.md5(data).hexdigest()==item['md5'],name)
        assets.append(item)
    return dict(id=pid,en=en,zh=zh,repository=base+repo,release=a['html_url'],tag=tag,commit=commit,
                version=version,version_doi=doi,concept_doi=concept,date=m['publication_date'],
                title=m['title'],author='Huang, Man',license='CC-BY-4.0',files=assets)

def render(records):
    matrix = ['# Editions and downloads · 三库版本与下载','',
              '[English](README.md) · [中文](README.zh-CN.md) · [JSON](releases.json) · [Citing a source · 引用指南](CITING.md)','',
              '| Work · 作品 | Release · 下载 | Date · 日期 | Version DOI · 版本 | All versions · 作品 DOI |',
              '|---|---|---|---|---|']
    cites = ['# Citation guide · 引用指南','',
             'Cite the edition you consulted. Add the sense ID, theorem number and assumptions, or CORE section. For a comparison, cite each edition separately. Use the concept DOI to refer to the whole version history.','',
             '引用实际查阅的版本，并注明义项编号、定理号与前提或 CORE 节号。比较两个版本时分别列出两条引文。指向整部作品的版本集合时使用作品 DOI。','',
             '[Version history · 版本与历史](RELEASES.md) · [English](README.md) · [中文](README.zh-CN.md)','']
    for x in records:
        repo,v,d,c=x['repository'],x['version'],x['version_doi'],x['concept_doi']
        matrix.append(f"| [{x['en']} · {x['zh']}]({repo}) | [{v}]({x['release']}) | {x['date']} | [{d}](https://doi.org/{d}) | [{c}](https://doi.org/{c}) |")
        cites.extend([f"## {x['en']} · {x['zh']}",'',f"Huang, M. ({x['date'][:4]}). *{x['title']}* ({v}). Zenodo. https://doi.org/{d}",'',f"[CITATION.cff]({repo}/blob/{x['commit']}/CITATION.cff) · [GitHub history · 历史发行]({repo}/releases)",''])
    matrix.extend(['','## Files · 附件','','[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · SHA-256 and byte counts are in [releases.json](releases.json). GitHub may normalize download names. 下列原名对应 GitHub 下载地址，按索引中的字节数与 SHA-256 核验。'])
    for x in records:
        matrix.extend(['',f"### {x['zh']} · {x['version']}",'']+[f"- [{f['name']}]({f['download']})" for f in x['files']])
    return {'releases.json':json.dumps(dict(schema_version=1,works=records),ensure_ascii=False,indent=2)+'\n',
            'RELEASES.md':'\n'.join(matrix)+'\n','CITING.md':'\n'.join(cites)}
if __name__=='__main__':
    previous = {x['id']:x for x in json.loads(Path('releases.json').read_text())['works']}
    audit = os.environ.get('AUDIT_WORK', '') or 'changes'
    if os.environ.get('GITHUB_EVENT_NAME')=='schedule':
        audit = dict(zip([1,11,21],[w[0] for w in works])).get(datetime.now(timezone.utc).day,'changes')
    require(audit in ['changes']+[w[0] for w in works], 'unknown audit selection')
    result = []
    for w in works:
        mode = False
        if audit==w[0]:
            mode = 'direct' if os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' else 'registry'
        result.append(collect(w,previous[w[1]],mode))
    print('Version policy:',version_policy.validate(previous,result),flush=True)
    for item in result:
        if item == previous[item['id']]:
            continue
        repo = item['repository'].removeprefix(base)
        path = f"repos/huangmanresearch/{repo}/contents/CITATION.cff?ref={item['commit']}"
        cff = subprocess.check_output(['gh','api',path,'-H','Accept: application/vnd.github.raw+json']).decode()
        version_policy.check_citation(item,cff)
    print('Verified',len(result),'works and',sum(len(x['files']) for x in result),'files',flush=True)
    for path,body in render(result).items():
        Path(path).write_text(body)
