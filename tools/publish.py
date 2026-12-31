#!/usr/bin/env python3
"""Verify official chapter archives, encode speech MP3s, publish two complete releases."""
import argparse, concurrent.futures, hashlib, http.client, json, os, pathlib, re, ssl, subprocess, time, urllib.error, urllib.parse, urllib.request, zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
REPO='Persie0/bible'
BASE=f'https://api.github.com/repos/{REPO}'
TAG={'ot':'bsb-audio-ot-v1','nt':'bsb-audio-nt-v1'}
COUNTS={'ot':929,'nt':260}
LICENSE='https://creativecommons.org/publicdomain/zero/1.0/'
SOURCE='https://www.audiotreasure.com/content/BSB/index.htm'


def require(condition, message):
    if not condition: raise ValueError(message)


def read_index():
    data=json.loads((ROOT/'source-index.json').read_text())
    for key,count in COUNTS.items():
        entries=data[key]['entries']
        require(len(entries)==count and len({e['name'] for e in entries})==count,'invalid source index')
    return data


def output_name(name):
    require(re.fullmatch(r'BSB_\d{2}_[A-Za-z0-9]+_\d{3}_H\.m4a',name) is not None, f'unexpected chapter name {name}')
    return name[:-4]+'.mp3'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def verify_zip(path,spec):
    require(path.stat().st_size==spec['bytes'],f'archive size mismatch: {path.name}')
    with zipfile.ZipFile(path) as z:
        info=z.infolist()
        require(len(info)==len(spec['entries']),'unexpected chapter count')
        actual={x.filename:(x.file_size,f'{x.CRC:08x}') for x in info}
        expected={e['name']:(e['bytes'],e['crc32']) for e in spec['entries']}
        require(actual==expected,'unexpected ZIP chapter names, sizes or CRCs')
        require(len(actual)==len(info),'duplicate chapter entry')
        for name in actual:output_name(name)


def probe(path):
    j=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=codec_name,channels,sample_rate,bit_rate,duration','-of','json',str(path)]))
    require(len(j['streams'])==1,'missing audio stream')
    return j['streams'][0]


def convert(src,dst):
    inp=probe(src)
    require(inp['codec_name']=='aac',f'not AAC: {src.name}')
    temp=dst.with_suffix('.partial.mp3')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-y','-i',str(src),'-map','0:a:0','-vn','-ac','1','-ar','22050','-c:a','libmp3lame','-b:a','24k','-map_metadata','-1',str(temp)],check=True)
    out=probe(temp)
    require(out['codec_name']=='mp3' and int(out['channels'])==1 and int(out['sample_rate'])==22050 and int(out['bit_rate'])==24000,'wrong MP3 encoding')
    require(float(inp['duration'])>0 and abs(float(out['duration'])-float(inp['duration']))<0.15,'duration mismatch')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(temp),'-f','null','-'],check=True)
    temp.replace(dst)
    return {'name':dst.name,'bytes':dst.stat().st_size,'sha256':sha(dst),'duration_seconds':round(float(out['duration']),3),'source_name':src.name,'source_bytes':src.stat().st_size,'source_sha256':sha(src)}


def build(section,spec,work):
    dest=work/section; dest.mkdir(parents=True,exist_ok=True)
    archive=work/(section+'.zip')
    if not archive.exists() or archive.stat().st_size!=spec['bytes']:
        part=archive.with_suffix('.part')
        subprocess.run(['curl','--fail','--location','--retry','5','--retry-all-errors','--connect-timeout','30','--max-time','3600','--output',str(part),spec['url']],check=True)
        part.replace(archive)
    verify_zip(archive,spec)
    archive_sha=sha(archive)
    print(section,'source ZIP SHA256',archive_sha,flush=True)
    extracted=work/(section+'-sources');extracted.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for e in spec['entries']:
            # exact allowlisted names, ZipFile.read verifies entry CRC
            (extracted/e['name']).write_bytes(z.read(e['name']))
    def one(e):
        name=e['name']; return convert(extracted/name,dest/output_name(name))
    records=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 2)) as pool:
        for i,row in enumerate(pool.map(one,spec['entries']),1):
            row['url']=f'https://github.com/{REPO}/releases/download/{TAG[section]}/{row["name"]}'
            row['book_number']=int(row['name'].split('_')[1]);row['chapter']=int(row['name'].split('_')[3]);records.append(row)
            if i%50==0 or i==len(spec['entries']):print(f'{section}: validated {i}/{len(spec["entries"])} chapters',flush=True)
    require(len(records)==COUNTS[section],'wrong number of converted chapters')
    manifest={'translation':'Berean Standard Bible','narrator':'Barry Hays','license':'CC0-1.0','license_url':LICENSE,'publisher_license':'https://bereanbible.com/audio/','source':SOURCE,'source_archive':spec['url'],'archive_sha256':archive_sha,'encoder':'MP3 LAME mono 22050 Hz 24 kbps CBR','chapter_count':len(records),'total_bytes':sum(r['bytes'] for r in records),'total_source_bytes':sum(r['source_bytes'] for r in records),'chapters':records}
    path=dest/'chapters.json';path.write_text(json.dumps(manifest,indent=2)+'\n')
    print(section,'converted bytes',manifest['total_bytes'],'from',manifest['total_source_bytes'],flush=True)
    return records+[{'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)}]


def api(method,url,payload=None,ctype='application/json'):
    require(url.startswith(BASE+'/') or url==BASE or url.startswith(f'https://uploads.github.com/repos/{REPO}/releases/'),'not the target release API')
    headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','Content-Type':ctype,'User-Agent':'Persie0-bible-release'}
    if method=='GET' and url.startswith(BASE+'/releases?'):
        # Avoid serving an old page after a preceding run created a draft.
        headers['Cache-Control']='no-cache'
    if payload is not None and not isinstance(payload,bytes):payload=json.dumps(payload).encode()
    req=urllib.request.Request(url,data=payload,headers=headers,method=method)
    for attempt in range(10):
        try:
            with urllib.request.urlopen(req,timeout=120) as res:
                raw=res.read(); return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            status=e.code;headers=e.headers
            if status not in (403,429,500,502,503,504):raise
            # An ambiguous write may already have created an asset or draft.
            # Reconcile the managed inventory on a future run; never replay it blindly.
            if method=='POST' and status>=500 and (url==BASE+'/releases' or url.startswith('https://uploads.github.com/')):raise
            retry=headers.get('Retry-After')
            if retry is not None: delay=max(1,int(retry))
            elif headers.get('X-RateLimit-Remaining')=='0':delay=max(1,int(headers.get('X-RateLimit-Reset','0'))-int(time.time())+5)
            elif status in (403,429):delay=min(3600,60*2**attempt)
            else:delay=min(60,2**attempt)
            print('GitHub API response',status,'retry after',delay,'seconds',flush=True);time.sleep(delay)
        except (ConnectionError,TimeoutError,http.client.IncompleteRead,ssl.SSLEOFError,urllib.error.URLError) as error:
            # GET is read-only. Retry a lost/truncated response, but never infer
            # that an interrupted POST/PATCH did not commit or retry its write.
            if method!='GET' or not retryable_transport(error) or attempt>=3:raise
            delay=2**(attempt+1)
            print('GitHub GET transport interrupted:',type(error).__name__,f'retrying in {delay}s',flush=True);time.sleep(delay)
    raise RuntimeError('GitHub API retry limit exceeded')


class UnstableReleaseInventory(ValueError):
    pass


def pages(url):
    # An offset-paged release inventory can shift if a draft was just added.
    # Discard the whole partial scan, not just its duplicated page, and
    # retry from page 1. Never silently deduplicate or infer missing tags.
    for attempt in range(4):
        try:
            return page_scan(url)
        except UnstableReleaseInventory:
            if attempt==3:raise
            delay=2**(attempt+1)
            print('Unstable release inventory; restarting complete scan in',delay,'seconds',flush=True)
            time.sleep(delay)


def page_scan(url):
    # A release embeds its entire asset list (up to 1,000 per release), so
    # a default 100-release page grows to tens of MB and can be truncated.
    # Scan all small pages, including authenticated drafts. A tag-only lookup
    # could miss an existing draft or a duplicate tag on another page.
    releases=url==BASE+'/releases'
    size=2 if releases else 100
    max_pages=250 if releases else 99
    result=[]
    seen=set()
    for page in range(1,max_pages+1):
        items=api('GET',url+('?' if '?' not in url else '&')+f'per_page={size}&page={page}')
        require(isinstance(items,list) and len(items)<=size,'invalid paginated response')
        if releases:
            for item in items:
                require(isinstance(item,dict) and type(item.get('id')) is int
                        and item['id']>0 and isinstance(item.get('tag_name'),str)
                        and bool(item['tag_name']), 'invalid release inventory')
                if item['id'] in seen:raise UnstableReleaseInventory('unstable release inventory')
                seen.add(item['id'])
        result.extend(items)
        if len(items)<size:return result
    raise RuntimeError('unexpectedly large collection')


def asset_matches(asset,record):
    return asset.get('state')=='uploaded' and asset.get('name')==record['name'] and asset.get('size')==record['bytes'] and asset.get('digest')=='sha256:'+record['sha256']


def draft(section):
    tag=TAG[section];name='Berean Standard Bible audio — '+('Old Testament' if section=='ot' else 'New Testament')+' (MP3 v1)'
    notes=f'Barry Hays narration, {COUNTS[section]} chapters, CC0 1.0. Individual MP3 files at 24 kbps CBR, mono, 22.05 kHz. Source: {SOURCE}\nPublisher license: https://bereanbible.com/audio/\nCC0: {LICENSE}\nIntegrity and chapter mapping: chapters.json.\n\nManaged by tools/publish.py; edition bsb-audio-v1.'
    found=[x for x in pages(BASE+'/releases') if x['tag_name']==tag]
    require(len(found)<=1,'duplicate release tag')
    if found:
        require('Managed by tools/publish.py; edition bsb-audio-v1.' in (found[0].get('body') or ''),'existing unrelated release; refusing overwrite')
        return found[0]
    return api('POST',BASE+'/releases',{'tag_name':tag,'target_commitish':os.environ['GITHUB_SHA'],'name':name,'body':notes,'draft':True,'prerelease':False})


def upload_all(section,release,records,work,*,strict_transport=False):
    asset_url=BASE+f'/releases/{release["id"]}/assets'; expected={r['name']:r for r in records}
    def inventory():
        listed=pages(asset_url)
        assets={a['name']:a for a in listed}
        if strict_transport:require(len(assets)==len(listed),'duplicate remote asset names')
        return assets
    if strict_transport:require(len(expected)==len(records),'duplicate expected asset names')
    assets=inventory()
    require(set(assets)<=set(expected),'unexpected pre-existing release assets')
    if strict_transport:
        for name,existing in assets.items():
            if asset_matches(existing,expected[name]):continue
            require(release['draft'],'published release does not match; refusing mutation')
            require(existing.get('state')=='starter' and existing.get('size')==0,'preexisting asset differs: '+name)
            require(type(existing.get('size')) is int and type(existing.get('id')) is int
                    and existing['id']>0,'unverified starter identity: '+name)
    for i,rec in enumerate(records,1):
        name=rec['name'];existing=assets.get(name)
        if existing and asset_matches(existing,rec):continue
        require(release['draft'],'published release does not match; refusing mutation')
        path=work/section/name
        if strict_transport:require(sha(path)==rec['sha256'] and path.stat().st_size==rec['bytes'],'local file changed')
        if existing:
            require(existing.get('state')=='starter' and existing.get('size',None if strict_transport else 0)==0,'preexisting asset differs: '+name)
            api('DELETE',BASE+f'/releases/assets/{existing["id"]}')
        if not strict_transport:require(sha(path)==rec['sha256'],'local file changed')
        upload_url=release['upload_url'].split('{')[0]+'?'+urllib.parse.urlencode({'name':name})
        for attempt in range(6):
            try:
                uploaded=api('POST',upload_url,path.read_bytes(),'audio/mpeg' if name.endswith('.mp3') else 'application/json')
                require(asset_matches(uploaded,rec),'upload digest or size mismatch: '+name)
                break
            except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as e:
                # Strict callers must refresh release identity and permissions
                # before relisting, retrying or removing a starter.
                if strict_transport:raise
                # Reconcile a possible committed asset after an ambiguous error, then retry only absent/starter entries.
                fresh={a['name']:a for a in pages(asset_url)}.get(name)
                if fresh and asset_matches(fresh,rec):break
                if fresh:
                    require(fresh.get('state')=='starter' and fresh.get('size',0)==0,'unexpected remote asset: '+name)
                    api('DELETE',BASE+f'/releases/assets/{fresh["id"]}')
                if attempt==5:raise
                time.sleep(min(60,2**(attempt+1)))
        time.sleep(1.5)
        if i%25==0 or i==len(records): print(f'{section}: uploaded {i}/{len(records)} individual assets',flush=True)
    assets=inventory()
    require(set(assets)==set(expected) and all(asset_matches(assets[n],rec) for n,rec in expected.items()),'release assets failed integrity check')
    print(section,'verified',len(assets),'assets against SHA256 and byte lengths',flush=True)


# A missing response does not imply a failed POST. Restart the entire asset
# reconciler with refreshed release identity/permissions; never blindly repost.
UPLOAD_PASSES = 4
TRANSPORT_ERRORS = (ConnectionError, TimeoutError, http.client.RemoteDisconnected,
                    http.client.IncompleteRead, ssl.SSLEOFError)


def retryable_transport(error):
    return (isinstance(error, TRANSPORT_ERRORS)
            or (isinstance(error, urllib.error.URLError)
                and not isinstance(error, urllib.error.HTTPError)
                and isinstance(error.reason, TRANSPORT_ERRORS)))


def refresh_managed_release(release, expected_tag, marker):
    ident=release.get('id'); upload_url=release.get('upload_url')
    require(type(ident) is int and ident>0 and isinstance(upload_url,str)
            and upload_url.split('{')[0]==f'https://uploads.github.com/repos/{REPO}/releases/{ident}/assets'
            and release.get('tag_name')==expected_tag and marker in (release.get('body') or '')
            and isinstance(release.get('draft'),bool), 'release identity changed during upload recovery')
    current=api('GET',BASE+f'/releases/{ident}')
    require(current.get('id')==ident and current.get('tag_name')==expected_tag
            and marker in (current.get('body') or '') and current.get('upload_url')==upload_url
            and isinstance(current.get('draft'),bool), 'release identity changed during upload recovery')
    return current


def upload_reconciled(section,release,records,work,*,expected_tag,marker):
    for attempt in range(UPLOAD_PASSES):
        try:
            current=refresh_managed_release(release,expected_tag,marker)
            upload_all(section,current,records,work,strict_transport=True)
            return current
        except (ConnectionError,TimeoutError,http.client.IncompleteRead,ssl.SSLEOFError,urllib.error.URLError) as error:
            if not retryable_transport(error) or attempt+1==UPLOAD_PASSES:raise
            delay=2**(attempt+1)
            print(section,'upload transport interrupted:',type(error).__name__,f'reconciling draft again in {delay}s',flush=True)
            time.sleep(delay)


def main():
    p=argparse.ArgumentParser();p.add_argument('--work',type=pathlib.Path,default=ROOT/'work');p.add_argument('--publish',action='store_true');args=p.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    data=read_index();results={s:build(s,data[s],args.work) for s in COUNTS}
    if not args.publish:return
    require(os.environ.get('GITHUB_REPOSITORY')==REPO,'wrong target repository')
    require(os.environ.get('GITHUB_REF')=='refs/heads/main','publication only from main')
    releases={s:draft(s) for s in COUNTS}
    for s in COUNTS:upload_all(s,releases[s],results[s],args.work)
    for s,r in releases.items():
        if r['draft']:api('PATCH',BASE+f'/releases/{r["id"]}',{'draft':False,'make_latest':'false'})
        print('Published',f'https://github.com/{REPO}/releases/tag/{TAG[s]}',flush=True)

if __name__=='__main__':main()
