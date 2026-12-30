#!/usr/bin/env python3
"""Align precomputed BSB word time facts to the actual published MP3 chapter files."""
import argparse, concurrent.futures, hashlib, json, math, os, pathlib, shutil, subprocess, tempfile, time, zipfile, re, zlib
import numpy as np
from scipy.signal import correlate
import publish as release_api

ROOT=pathlib.Path(__file__).resolve().parents[1]
UPSTREAM='https://github.com/BSB-publishing/bsb-align.git'
UPSTREAM_SHA='bdb859afc427b215b78e12ee4a7798c32b7b91e0'
REFERENCE='https://openbible.com/audio/hays/BSB_00_Chapters_Hays.zip'
REFERENCE_SIZE=4017984927
REFERENCE_SHA="e63eea6120ccbb6aac4b3fed8857a22c9e6cb91e909a6806160c89ff0e86164b"
REPO=release_api.REPO
BASE=release_api.BASE
RATE=8000
TAGS={'ot':'bsb-timings-ot-v1','nt':'bsb-timings-nt-v1'}
NOTICE='Word alignment adapted from BSB-publishing/bsb-align at '+UPSTREAM_SHA+'; copyright notice/Lars Gson MIT license retained. BSB text and Hays audio are public domain. Original output is machine-generated; times are approximate, not manually verified.'


def require(c,m):
    if not c:raise ValueError(m)


def source_words_path(name):
    parts=name.split('_');require(len(parts)==5 and parts[0]=='BSB' and parts[4]=='H.mp3','invalid BSB MP3 name')
    book=parts[2].upper();book={'TTS':'TIT'}.get(book,book);chapter=parts[3]
    return f'{book}/{book}_{chapter}_words.json'


def pcm(path):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-hide_banner','-v','error','-xerror','-i',str(path),'-map','0:a:0','-ac','1','-ar',str(RATE),'-f','f32le','-']),dtype=np.float32)


def match(src,dst):
    n=min(len(src),len(dst));require(n>=RATE*2,'recording too short')
    require(abs(len(src)-len(dst))<=RATE*.5,'audio durations differ by more than 0.5 seconds')
    # Compare windows across the decoded chapter, not just its duration or opening.
    # Offset searches use normalized cross correlation and a bounded +/-0.5s lag.
    pad=RATE//2;win=min(8*RATE,max(RATE//2,int(n*.20)))
    offsets=[];corrs=[]
    for frac in [0.05,0.25,0.5,0.75,0.9]:
        i=max(pad,int(frac*(n-win-pad)));i=min(i,n-win-pad)
        if i<pad:continue
        ref=np.asarray(src[i:i+win],dtype=np.float64);ref-=np.mean(ref)
        if np.linalg.norm(ref)<.00001:continue
        seg=np.asarray(dst[i-pad:i+win+pad],dtype=np.float64)
        raw=correlate(seg,ref,mode='valid',method='fft')
        cs=np.concatenate(([0.],np.cumsum(seg)));cs2=np.concatenate(([0.],np.cumsum(seg*seg)))
        ss=cs[win:]-cs[:-win];ss2=cs2[win:]-cs2[:-win]
        den=np.sqrt(np.maximum(ss2-ss*ss/win,1e-20))*np.linalg.norm(ref)
        score=raw/den;idx=int(np.argmax(score));offsets.append((idx-pad)/RATE);corrs.append(float(score[idx]))
    require(len(offsets)>=3 and min(corrs)>=.9,'audio waveform match insufficient')
    require(max(offsets)-min(offsets)<=.015,'inconsistent audio offset; possible timing drift')
    return {'offset_seconds':round(float(np.median(offsets)),6),'min_correlation':round(min(corrs),5),'window_offsets_seconds':[round(t,6) for t in offsets],'window_count':len(offsets),'reference_seconds':round(len(src)/RATE,6),'decoded_mp3_seconds':round(len(dst)/RATE,6)}


def shift_words(obj,offset,duration):
    result={'book':obj['book'],'chapter':obj['chapter'],'verses':{}}
    require(math.isfinite(offset) and math.isfinite(duration) and duration>0,'invalid timebase')
    prev=-1.;quality={'words':0,'low_score_words':0,'very_short_words':0,'long_words':0,'boundary_clipped_words':0}
    for verse,arr in obj['verses'].items():
        require(str(verse).isdigit() and isinstance(arr,list),'invalid verse data')
        out=[]
        for w in arr:
            a,b=w['start'],w['end'];require(isinstance(w['text'],str) and w['text'].strip() and all(isinstance(t,(int,float)) and math.isfinite(t) for t in (a,b)) and 0<=a<=b and a>=prev-0.001,'invalid upstream word interval')
            prev=a;score=w.get('score');require(score is None or isinstance(score,(int,float)) and math.isfinite(score) and 0<=score<=1,'invalid confidence score')
            start,end=a+offset,b+offset
            require(-.15<=start<=end<=duration+.15,'word timing outside verified audio duration')
            if start<0 or end>duration:quality['boundary_clipped_words']+=1
            start,end=max(0,min(duration,start)),max(0,min(duration,end))
            row={'text':w['text'],'start':round(start,6),'end':round(end,6)}
            if score is not None:row['score']=score
            quality['words']+=1;quality['low_score_words']+=int(score is not None and score<.5);quality['very_short_words']+=int(b-a<.025);quality['long_words']+=int(b-a>3)
            out.append(row)
        result['verses'][verse]=out
    require(quality['words']>0,'empty chapter word timings')
    result['quality']=quality
    return result


def download(url,path,expected_size=None,expected_sha=None):
    tmp=path.with_suffix(path.suffix+'.part')
    subprocess.run(['curl','--fail','--location','--silent','--show-error','--retry','5','--retry-all-errors','--connect-timeout','30','--max-time','7200','--output',str(tmp),url],check=True)
    if expected_size is not None:require(tmp.stat().st_size==expected_size,'download length mismatch')
    if expected_sha is not None:require(release_api.sha(tmp)==expected_sha,'download SHA256 mismatch')
    tmp.replace(path)


def upstream(work):
    u=work/'upstream'
    if not u.exists():
        subprocess.run(['git','clone','--no-checkout','--filter=blob:none',UPSTREAM,str(u)],check=True)
        subprocess.run(['git','-C',str(u),'checkout','--detach',UPSTREAM_SHA],check=True)
    require(subprocess.check_output(['git','-C',str(u),'rev-parse','HEAD'],text=True).strip()==UPSTREAM_SHA,'upstream alignment version mismatch')
    require(len(list((u/'output').rglob('*_words.json')))==1189,'upstream alignment chapter count mismatch')
    return u


def audio_assets():
    data=release_api.read_index();rels=release_api.pages(BASE+'/releases');result={}
    for s,tag in release_api.TAG.items():
        matched=[r for r in rels if r['tag_name']==tag and not r['draft']];require(len(matched)==1,f'{tag} not published yet')
        remote=release_api.pages(BASE+f'/releases/{matched[0]["id"]}/assets')
        audio={r['name']:r for r in remote if r['name'].endswith('.mp3')}
        expect={release_api.output_name(e['name']) for e in data[s]['entries']}
        require(set(audio)==expect,'published audio chapter set differs from source index')
        for a in audio.values():require(a['state']=='uploaded' and a['digest'].startswith('sha256:') and a['browser_download_url'].startswith(f'https://github.com/{REPO}/releases/download/{tag}/'),'invalid published asset')
        result[s]=audio
    return result


def extract_reference(archive,name,dest):
    # All publisher MP3s use Deflate64 (ZIP method 9), which Python's
    # zipfile can inspect but cannot decompress. Info-ZIP supports method 9.
    require(re.fullmatch(r'BSB_[0-9]{2}_[A-Za-z0-9]{3}_[0-9]{3}_H\.mp3',name),'invalid exact reference chapter name')
    with zipfile.ZipFile(archive) as z:
        info=z.getinfo(name)
        require(not info.is_dir() and 0<info.file_size<=64*1024*1024,'invalid reference chapter size')
        require(info.compress_type in (0,8,9),'unsupported reference ZIP method')
        # No shell, wildcard, or extraction to member-controlled path.
        if info.compress_type==9:
            r=subprocess.run(['unzip','-p',str(archive),name],capture_output=True,timeout=60)
            require(r.returncode==0,'Deflate64 extraction failed')
            data=r.stdout
        else:data=z.read(info)
        require(len(data)==info.file_size and zlib.crc32(data)==info.CRC,'reference ZIP member length/CRC mismatch')
        dest.write_bytes(data)


def chapter(name,asset,reference_zip,upstream_dir,out):
    # The reference audio member is exact named publisher chapter (not user-provided archives).
    with tempfile.TemporaryDirectory() as td:
        td=pathlib.Path(td);ref=td/'source.mp3';target=td/'published.mp3'
        extract_reference(reference_zip,name,ref)
        require(ref.stat().st_size>0,'empty reference audio')
        hays_sha=release_api.sha(ref);asset_sha=asset['digest'].split(':',1)[1]
        download(asset['browser_download_url'],target,asset['size'],asset_sha)
        alignment=match(pcm(ref),pcm(target))
        path=upstream_dir/'output'/source_words_path(name);raw=path.read_bytes();data=json.loads(raw)
        code,filename=source_words_path(name).split('/');require(data['book']==code and int(data['chapter'])==int(filename.split('_')[1]),'chapter mismatch in upstream timing data')
        adjusted=shift_words(data,alignment['offset_seconds'],alignment['decoded_mp3_seconds'])
        adjusted['audio']={'name':name,'sha256':asset_sha,'url':asset['browser_download_url']}
        adjusted['reference']={'url':'https://openbible.com/audio/hays/'+name,'sha256':hays_sha,'upstream_url':f'https://github.com/BSB-publishing/bsb-align/blob/{UPSTREAM_SHA}/output/'+source_words_path(name),'upstream_sha256':hashlib.sha256(raw).hexdigest(),'alignment':alignment}
        # Scores are original automated alignment estimates, not ground truth or confidence in the transfer.
        adjusted['timing_method']='publisher automatic word alignment; chapter audio offset verified by waveform correlation; approximate'
        p=out/(name.removesuffix('.mp3')+'_words.json');p.write_text(json.dumps(adjusted,ensure_ascii=False,separators=(',',':'))+'\n')
        return {'name':p.name,'bytes':p.stat().st_size,'sha256':release_api.sha(p),'audio_sha256':asset_sha,'quality':adjusted['quality'],'alignment':alignment}


def timing_draft(section,count):
    tag=TAGS[section];name='Berean Standard Bible word timings — '+('Old Testament' if section=='ot' else 'New Testament')+' (JSON v1)'
    notes=f'{count} chapter word-level JSON files, synchronized to published Barry Hays MP3s. {NOTICE}\nSee timing-index.json for validation and any excluded chapters. LICENSE-bsb-align.json retains upstream notice.\n\nManaged by tools/timings.py; bsb-timings-v1.'
    found=[r for r in release_api.pages(BASE+'/releases') if r['tag_name']==tag];require(len(found)<=1,'duplicate release')
    if found:
        require('Managed by tools/timings.py; bsb-timings-v1.' in (found[0].get('body') or ''),'existing unrelated release')
        return found[0]
    return release_api.api('POST',BASE+'/releases',{'tag_name':tag,'target_commitish':os.environ['GITHUB_SHA'],'name':name,'body':notes,'draft':True,'prerelease':False})


def main():
    p=argparse.ArgumentParser();p.add_argument('--work',type=pathlib.Path,required=True);p.add_argument('--publish',action='store_true');args=p.parse_args();work=args.work;work.mkdir(parents=True,exist_ok=True)
    require(os.environ.get('GITHUB_REPOSITORY')==REPO and os.environ.get('GITHUB_REF')=='refs/heads/main','publication target must be main in Persie0/bible')
    assets=audio_assets();u=upstream(work);ref=work/'reference.zip'
    if not ref.exists() or ref.stat().st_size!=REFERENCE_SIZE:download(REFERENCE,ref,REFERENCE_SIZE,REFERENCE_SHA)
    with zipfile.ZipFile(ref) as z:
        names=z.namelist();expected={n for a in assets.values() for n in a};require(len(names)==len(expected) and set(names)==expected,'source reference ZIP chapter mismatch')
    ref_sha=release_api.sha(ref);require(ref_sha==REFERENCE_SHA,'publisher reference archive SHA256 mismatch');print('Publisher reference archive SHA256:',ref_sha,flush=True)
    results={};failed={}
    for section,group in assets.items():
        out=work/section;out.mkdir(exist_ok=True)
        records=[];errors=[]
        def one(name):
            try:return chapter(name,group[name],ref,u,out),None
            except (ValueError,subprocess.CalledProcessError,zipfile.BadZipFile,FileNotFoundError) as e:return None,{'audio':name,'reason':str(e)[:250]}
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4,os.cpu_count() or 2)) as pool:
            for i,(r,e) in enumerate(pool.map(one,sorted(group)),1):
                if r:records.append(r)
                if e:errors.append(e)
                if i%25==0 or i==len(group):print(section,i,'processed',len(records),'matched',len(errors),'rejected',flush=True)
        failed[section]=errors;require(len(records)>0,'no matching chapters; not publishing')
        index=out/'timing-index.json';index.write_text(json.dumps({'translation':'Berean Standard Bible','narrator':'Barry Hays','notice':NOTICE,'cc0_text_audio':'https://bereanbible.com/audio/','source_commit':UPSTREAM_SHA,'source_archive_sha256':ref_sha,'expected_chapters':len(group),'matched_chapters':len(records),'excluded':errors,'chapters':records},indent=2)+'\n')
        (out/'LICENSE-bsb-align.json').write_text(json.dumps({'source':UPSTREAM,'commit':UPSTREAM_SHA,'notice':(u/'LICENSE').read_text()},indent=2)+'\n')
        results[section]=records+[{'name':f.name,'bytes':f.stat().st_size,'sha256':release_api.sha(f)} for f in [index,out/'LICENSE-bsb-align.json']]
    print('Timing chapter validation summary',json.dumps({s:{'matched':len(results[s])-2,'excluded':len(failed[s])} for s in results}),flush=True)
    if args.publish:
        drafts={s:timing_draft(s,len(results[s])-2) for s in results}
        for s in results:release_api.upload_all(s,drafts[s],results[s],work)
        for s,r in drafts.items():
            if r['draft']:release_api.api('PATCH',BASE+f'/releases/{r["id"]}',{'draft':False,'make_latest':'false'})
            print('Published',f'https://github.com/{REPO}/releases/tag/{TAGS[s]}',flush=True)

if __name__=='__main__':main()
