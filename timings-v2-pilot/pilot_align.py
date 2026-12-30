"""Conservative canonical BSB timestamps from overlapping CTC audio frames."""
import collections,csv,difflib,hashlib,json,math,pathlib,re,unicodedata
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent
REF_SHA='2ac3af1de52d4e68261cba91d85c320b7eadc6560e830d99e591767b8ff5ca96'
MODEL_SHA='02bcb2e690107934e4636ff883a2623f2f4a186530d42594296df87711789202'
VOCAB_SHA='b59065abf6bd25e5639a49a8223e4f7384a8c44c0284d06a6e841c7d5d6e0019'
MODEL_URL='https://huggingface.co/MixDirective/wav2vec2-base-960h-onnx/tree/0d4c5dd9249432d9c415ee33d53cad7a28159690'
PAT=re.compile(r"[^\W_]+(?:['’][^\W_]+)*",re.UNICODE)
CHAPTERS={'BSB_01_Gen_001_H':('GEN','Genesis',1),'BSB_19_Psa_119_H':('PSA','Psalm',119),'BSB_40_Mat_025_H':('MAT','Matthew',25),'BSB_43_Jhn_001_H':('JHN','John',1)}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def norm(s):return unicodedata.normalize('NFKC',s).upper().replace('’',"'").replace("'",'')
def acoustic(s):return unicodedata.normalize('NFKC',s).upper().replace('’',"'")
def canonical(reference,name,chapter):
    verses={}; words=[]
    with pathlib.Path(reference).open(encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(f,delimiter='\t')
        for _ in range(3):next(rows)
        for label,text in rows:
            m=re.fullmatch(re.escape(name)+r' '+str(chapter)+r':(\d+)',label)
            if not m:continue
            vid=m[1]
            if vid in verses:raise ValueError('duplicate verse '+vid)
            verses[vid]={'text':text,'words':[]}
            for tok in PAT.finditer(text):
                w={'text':tok[0],'char_start':tok.start(),'char_end':tok.end(),'verse':vid,'index':len(words)}
                words.append(w);verses[vid]['words'].append(w)
    if not verses:raise ValueError('missing chapter')
    return verses,words
def softmax(z):
    p=np.exp(z-z.max(axis=1,keepdims=True));return p/p.sum(axis=1,keepdims=True)
def score(chars):
    p=[c[3] for c in chars]
    return (math.exp(sum(math.log(max(x,1e-12)) for x in p)/len(p)),min(p))
def greedy(p,vocab):
    inv={v:k for k,v in vocab.items()}; seq=p.argmax(1); words=[]; ch=[]
    def end_word():
        if ch:
            text=''.join(c[0] for c in ch)
            if text.strip("'"):
                avg,mi=score(ch);words.append({'text':text,'lo':ch[0][1],'hi':ch[-1][2],'score':avg,'min':mi})
            ch.clear()
    i=0
    while i<len(seq):
        j=i+1
        while j<len(seq) and seq[j]==seq[i]:j+=1
        tok=inv[int(seq[i])]
        if tok=='|':end_word()
        elif len(tok)==1 and (tok.isalpha() or tok=="'"):
            ch.append((tok,i,j,float(p[i:j,seq[i]].max())))
        elif tok not in ('<pad>',):end_word()
        i=j
    end_word();return words
def exact_matches(ref,asr):
    a=[norm(w['text']) for w in ref];b=[norm(w['text']) for w in asr]
    return difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_matching_blocks()
def ctc_path(p,target):
    # Standard expanded-state CTC Viterbi. Blank between repetitions is mandatory.
    T=len(p); m=len(target)
    if m==0:return [],0.0
    if T<m+sum(x==y for x,y in zip(target,target[1:])):return None,None
    labels=np.zeros(m*2+1,dtype=np.int32);labels[1::2]=target
    logp=np.log(np.maximum(p,1e-12));S=len(labels)
    skip=np.zeros(S,dtype=bool);skip[2:]=(labels[2:]!=0)&(labels[2:]!=labels[:-2])
    prev=np.full(S,-np.inf,dtype=np.float32);prev[0]=0
    back=np.empty((T,S),np.uint8)
    for t in range(T):
        a=prev;b=np.r_[-np.inf,prev[:-1]];c=np.r_[-np.inf,-np.inf,prev[:-2]];c[~skip]=-np.inf
        which=np.where(b>a,1,0);best=np.maximum(a,b);which=np.where(c>best,2,which)
        prev=np.maximum(best,c)+logp[t,labels];back[t]=which
    s=S-1 if prev[-1]>prev[-2] else S-2
    if not np.isfinite(prev[s]):return None,None
    val=float(prev[s]);by=[[] for _ in target]
    for t in range(T-1,-1,-1):
        if s%2:by[s//2].append(t)
        s-=int(back[t,s])
    if s!=0 or any(not x for x in by):return None,None
    return [(min(x),max(x)+1,float(p[x,target[k]].max())) for k,x in enumerate(by)],val
def force_gap(p,lo,hi,words,vocab):
    if not (0<=lo<hi<=len(p)) or hi-lo>500 or not 1<=len(words)<=8:return None
    ids=[];ranges=[]
    for w in words:
        s=acoustic(w['text'])
        if not s or any(c not in vocab for c in s):return None
        if ids:ids.append(vocab['|'])
        a=len(ids);ids.extend(vocab[c] for c in s);ranges.append((a,len(ids)))
    path,_=ctc_path(p[lo:hi],ids)
    if path is None:return None
    out=[]
    for a,b in ranges:
        z=path[a:b];vals=[x[2] for x in z]
        out.append({'lo':lo+z[0][0],'hi':lo+z[-1][1],'score':math.exp(sum(math.log(max(v,1e-12)) for v in vals)/len(vals)),'min':min(vals)})
    return out
def span(c,samples):
    # Frame centers from 400-sample receptive field, 320-sample stride.
    return round(max(0,(c['lo']*320+40)/16000),4),round(min(samples,(c['hi']*320+40))/16000,4)
def quality(c,w):
    duration=(c['hi']-c['lo'])*0.02
    return c['score']>=0.60 and c['min']>=0.08 and 0.02<=duration<=max(1.7,len(w['text'])*.21)
def align(p,words,vocab,samples):
    g=greedy(p,vocab); blocks=exact_matches(words,g)
    matches={}; candidates={}; gaps=[]
    for b in blocks:
        if b.size==0:break
        for off in range(b.size):
            i=b.a+off;j=b.b+off
            matches[i]=j
            c=dict(g[j]);c['method']='greedy_exact';c['block_size']=b.size
            candidates[i]=c
    ix=sorted(matches)
    for a,b in zip(ix,ix[1:]):
        if b<=a+1:continue
        lo=g[matches[a]]['hi'];hi=g[matches[b]]['lo']; c=force_gap(p,lo,hi,words[a+1:b],vocab)
        gaps.append({'first':a+1,'last':b-1,'left':lo,'right':hi,'forced':c is not None})
        if c:
            for j,z in enumerate(c,a+1):candidates[j]={**z,'method':'forced_gap','block_size':0}
    out=[];last=0
    for i,w in enumerate(words):
        c=candidates.get(i)
        if c is None:
            out.append({**w,'start':None,'end':None,'score':None,'status':'unresolved','reason':'no_bounded_acoustic_candidate'});continue
        start,end=span(c,samples)
        # Exact lexical agreement is accepted with a contiguous contextual
        # match; a forced path must be corroborated by the second model.
        accepted=c['method']=='greedy_exact' and c['block_size']>=2 and quality(c,w)
        if start<last or end<=start:accepted=False
        z={**w,'start':start if accepted else None,'end':end if accepted else None,'score':round(c['score'],5),'min_character_score':round(c['min'],5),'method':c['method'],'status':'aligned' if accepted else 'review','candidate':{'start':start,'end':end}}
        if not accepted:z['reason']='requires_independent_corroboration'
        else:last=end
        out.append(z)
    return out,g,gaps
def validate(verses,words,duration):
    expected=[w for v in verses.values() for w in v['words']]
    assert len(words)==len(expected)
    last=0.0
    for a,b in zip(words,expected):
        for k in ('text','verse','index','char_start','char_end'):assert a[k]==b[k],(k,a,b)
        assert verses[a['verse']]['text'][a['char_start']:a['char_end']]==a['text']
        if a['status']=='aligned':
            assert last<=a['start']<a['end']<=duration+1e-6,(a,last,duration)
            assert a['score'] is not None and 0<=a['score']<=1
            last=a['end']
        else:assert a['start'] is None and a['end'] is None
def main():
    ref=ROOT/'inputs/bsb.txt'; assert sha(ref)==REF_SHA
    vp=ROOT/'model/vocab.json';assert sha(vp)==VOCAB_SHA;vocab=json.loads(vp.read_text())
    for a in json.loads((ROOT/'inputs/audio-manifest.json').read_text()):
        stem=pathlib.Path(a['name']).stem;code,name,chapter=CHAPTERS[stem]
        d=np.load(ROOT/'outputs'/(stem+'.npz'));assert str(d['audio_sha'])==a['sha256'] and str(d['model_sha'])==MODEL_SHA
        v,words=canonical(ref,name,chapter);samples=int(d['samples']); p=softmax(d['logits'])
        o,g,gaps=align(p,words,vocab,samples);validate(v,o,samples/16000)
        output={'schema_version':2,'pilot':True,'translation':'BSB','book':code,'chapter':chapter,'audio':a,'reference':{'url':'https://bereanbible.com/bsb.txt','sha256':REF_SHA},'model':{'url':MODEL_URL,'sha256':MODEL_SHA,'license':'Apache-2.0'},'decoded_audio_seconds':samples/16000,'time_unit':'seconds','status_note':'Estimated word acoustic spans from CTC emission frames; not verified human word boundaries. Null times are intentionally not invented.','verses':{id:{'text':z['text'],'words':[o[w['index']] for w in z['words']]} for id,z in v.items()}}
        (ROOT/'outputs'/(stem+'.candidate.json')).write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
        (ROOT/'outputs'/(stem+'.greedy.json')).write_text(json.dumps({'greedy':g,'gaps':gaps},indent=2)+'\n')
        print(stem,len(v),len(o),len(g),dict(collections.Counter(w['status'] for w in o)), 'methods',dict(collections.Counter(w.get('method') for w in o)),flush=True)
if __name__=='__main__':main()
