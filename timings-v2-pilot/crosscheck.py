"""Conservative, time-gated second-model corroboration. No reference prompt."""
import collections,difflib,hashlib,json,math,pathlib,statistics,bisect
import numpy as np
from pilot_align import ROOT,PAT,norm,CHAPTERS,validate,canonical,REF_SHA,MODEL_URL,MODEL_SHA
WHISPER_SHA='2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef'
WHISPER_URL='https://huggingface.co/Systran/faster-whisper-base.en/tree/3d3d5dee26484f91867d81cb899cfcf72b96be6c'
# Genesis 1 calibration: median CTC start lag 142.5 ms, end lag 62.5 ms
# vs independent Whisper timings. Use a conservative 120 ms start pre-roll
# and no end correction. Other three chapters are holdout.
PREROLL=.12
CENTER_SKEW=.06
MAX_CENTER=.35
MAX_END=.45
MIN_WHISPER_PROB=.35
def flat_whisper(raw):
    a=[]
    for z in raw:
        ts=PAT.findall(z['text'])
        for t in ts:
            a.append({**z,'text':t,'single_word':len(ts)==1})
    return a
def center(x):return (x['start']+x['end'])/2
def support_matches(words,asr):
    """Sparse maximum-count monotone exact-token mapping, minimum total timing
    error as tie-breaker. Each model's word is used at most once.
    Time gates use raw CTC candidate and independently decoded Whisper span.
    """
    lookup=collections.defaultdict(list)
    for j,w in enumerate(asr):
        if not w['single_word'] or not (0<=w['start']<w['end']) or w['probability']<MIN_WHISPER_PROB:continue
        lookup[norm(w['text'])].append(j)
    # Fenwick tree: best chain ending in a strictly earlier ASR index.
    states=[(0,0.0,None,None,None)]
    tree=[0]*(len(asr)+1)
    def better(a,b):return (states[a][0],-states[a][1])>(states[b][0],-states[b][1])
    def query(k):
        best=0
        while k:
            if better(tree[k],best):best=tree[k]
            k-=k&-k
        return best
    def add(k,idx):
        k+=1
        while k<len(tree):
            if better(idx,tree[k]):tree[k]=idx
            k+=k&-k
    for i,w in enumerate(words):
        c=w.get('candidate')
        if not c:continue
        pending=[]
        for j in lookup[norm(w['text'])]:
            a=asr[j];delta=abs(center(c)-center(a)-CENTER_SKEW)
            if delta>MAX_CENTER or abs(c['end']-a['end'])>MAX_END:continue
            k=query(j);states.append((states[k][0]+1,states[k][1]+delta,k,i,j));pending.append((j,len(states)-1))
        for j,k in pending:add(j,k)
    k=query(len(asr));out={}
    while k:
        _,_,k0,i,j=states[k];out[i]=j;k=k0
    return out
def token_list(s):return [norm(x) for x in PAT.findall(s)]
def lcs_count(a,b):
    # Exact LCS, faster bitset recurrence; not a greedy matcher.
    mask=collections.defaultdict(int)
    for j,x in enumerate(b):mask[x]|=1<<j
    row=0
    for x in a:
        u=row|mask[x];row=u & ~(u-((row<<1)|1))
    return row.bit_count()
def v1_stats(d,old):
    r={k:[norm(w['text']) for w in v['words']] for k,v in d['verses'].items()}
    v={k:[t for w in ws for t in token_list(w['text'])] for k,ws in old['verses'].items()}
    stro=lambda d:[x for k in sorted(d,key=int) for x in d[k]]
    return {'words':sum(map(len,v.values())),'canonical_verses':len(r),'v1_verses':len(v),'missing_verse_ids':sorted(set(r)-set(v),key=int),'same_verse_lcs':sum(lcs_count(a,v.get(k,[])) for k,a in r.items()),'chapter_lcs':lcs_count(stro(r),stro(v))}
def consensus(d,independent):
    words=[w for v in d['verses'].values() for w in v['words']]
    raw=flat_whisper(independent['words']); match=support_matches(words,raw)
    # No time estimate is promoted for a failed CTC candidate, even if an
    # ASR-only timestamp exists. Keep both candidates for review.
    out=[];previous_end=0; metrics=[];all_ctc_supported=0
    for i,w in enumerate(words):
        c=w.get('candidate');a=raw[match[i]] if i in match else None
        high=w.get('score') is not None and w['score']>=0.60 and w.get('min_character_score',0)>=0.08 and c and c['end']-c['start']<=max(1.7,len(w['text'])*.21)
        trusted=bool(high and a and (w['status']=='aligned' or w.get('method')=='forced_gap'))
        if w['status']=='aligned':all_ctc_supported+=1
        row={k:w[k] for k in ('text','char_start','char_end','index')}
        row.update({'start':None,'end':None,'score':w.get('score'),'status':'review','method':w.get('method')})
        if c:row['ctc_candidate']={**c,'min_character_score':w.get('min_character_score')}
        else:row['status']='unresolved'
        if a:row['whisper_candidate']={k:a[k] for k in ('start','end','probability')}
        if trusted:
            # Preroll cannot overlap the preceding accepted acoustic span.
            # Do not let a valid later word expand back across an uncertain word.
            prev_candidate=words[i-1].get('candidate') if i else None
            start=round(max(0,c['start']-PREROLL,previous_end,prev_candidate['end'] if prev_candidate else c['start']),4)
            end=c['end']
            if start<end<=d['decoded_audio_seconds']:
                row.update(start=start,end=end,status='aligned');previous_end=end
                metrics.append({'start_raw':abs(c['start']-a['start']),'start_adjusted':abs(start-a['start']),'end':abs(end-a['end']),'center_raw':abs(center(c)-center(a))})
            else:row['reason']='invalid_or_overlapping_final_span'
        if row['status']!='aligned':
            row['reason']=row.get('reason') or ('no_ctc_candidate' if not c else 'weak_ctc_evidence' if not high else 'no_time_consistent_exact_second_model_match' if not a else 'context_requires_review')
            if w['status']=='aligned':row['status']='ctc_only'
        out.append(row)
    result={k:v for k,v in d.items() if k not in ('verses','status_note')}
    result.update({'schema_version':2,'pilot':True,'translation':'BSB','status_note':'Complete canonical text. Only aligned words carry usable start/end. ctc_only, review and unresolved have null start/end; candidate spans are diagnostics, not verified word times. No human timing ground truth.','independent_model':{'url':WHISPER_URL,'sha256':WHISPER_SHA,'license':'MIT','unprompted':True},'alignment_policy':{'preroll_seconds':PREROLL,'temporal_match_center_skew_seconds':CENTER_SKEW,'temporal_match_max_center_delta_seconds':MAX_CENTER,'temporal_match_max_end_delta_seconds':MAX_END,'min_whisper_probability':MIN_WHISPER_PROB},'verse_text':{vid:v['text'] for vid,v in d['verses'].items()},'verses':{vid:[out[w['index']] for w in v['words']] for vid,v in d['verses'].items()}})
    for vid,v in result['verses'].items():
        assert len(v)==len(d['verses'][vid]['words'])
        assert all(result['verse_text'][vid][w['char_start']:w['char_end']]==w['text'] for w in v)
    last=0
    for row in out:
        if row['status']=='aligned':
            assert last<=row['start']<row['end']<=d['decoded_audio_seconds'];last=row['end']
        else:assert row['start'] is None and row['end'] is None
    status=dict(collections.Counter(w['status'] for w in out))
    def quant(name):
        x=[m[name] for m in metrics]
        return dict(zip(('median','p90','p95','max'),[round(float(z),4) for z in np.quantile(x,[.5,.9,.95,1])])) if x else {}
    result['quality']={'canonical_words':len(words),'canonical_verses':len(d['verses']),'ctc_exact_accepted':all_ctc_supported,'whisper_lexical_lcs':lcs_count([norm(w['text']) for w in words],[norm(x['text']) for x in raw]),'time_gated_exact_whisper_matches':len(match),'status_counts':status,'model_disagreement_seconds':{k:quant(k) for k in ('start_raw','start_adjusted','end','center_raw')},'corroborated_forced_gap_words':sum(w['status']=='aligned' and w['method']=='forced_gap' for w in out)}
    return result
def main():
    assert hashlib.sha256((ROOT/'inputs/bsb.txt').read_bytes()).hexdigest()==REF_SHA
    report=[]; audio={x['name']:x for x in json.loads((ROOT/'inputs/audio-manifest.json').read_text())};v1={x['name']:x for x in json.loads((ROOT/'inputs/v1-manifest.json').read_text())}
    target=ROOT/'pilot';target.mkdir(exist_ok=True)
    for stem,(code,name,chapter) in CHAPTERS.items():
        d=json.loads((ROOT/'outputs'/(stem+'.candidate.json')).read_text());raw=json.loads((ROOT/'outputs'/(stem+'.whisper.json')).read_text())
        assert d['audio']['sha256']==raw['audio_sha']==audio[stem+'.mp3']['sha256'] and raw['model_sha']==WHISPER_SHA
        assert abs(raw['duration']-d['decoded_audio_seconds'])<=.02
        v,expected=canonical(ROOT/'inputs/bsb.txt',name,chapter)
        assert v.keys()==d['verses'].keys() and [w['text'] for w in expected]==[w['text'] for z in d['verses'].values() for w in z['words']]
        oldname=stem+'_words.json';oldpath=ROOT/'inputs'/oldname
        assert hashlib.sha256(oldpath.read_bytes()).hexdigest()==v1[oldname]['sha256']
        old=json.loads(oldpath.read_text())
        result=consensus(d,raw);result['quality']['v1']=v1_stats(d,old)
        p=target/(stem+'_words_v2.json');p.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
        report.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'audio_sha256':audio[stem+'.mp3']['sha256'],'audio_seconds':result['decoded_audio_seconds'],**result['quality']})
        print(stem,json.dumps(report[-1]),flush=True)
    (target/'pilot-report.json').write_text(json.dumps({'pilot':True,'reference_sha256':REF_SHA,'ctc_model':{'url':MODEL_URL,'sha256':MODEL_SHA,'license':'Apache-2.0'},'independent_model':{'url':WHISPER_URL,'sha256':WHISPER_SHA,'license':'MIT'},'observed_runtime':{'python':'3.12.16','ffmpeg':'7.1.6','numpy':'2.6.0','onnxruntime_ctc':'1.23.2','faster_whisper':'1.2.1','ctranslate2':'4.9.5','cpu_threads_per_model':4},'chapters':report},indent=2)+'\n')
if __name__=='__main__':main()
