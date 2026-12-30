"""Re-transcribe independently selected real verse clips, without a text prompt."""
import hashlib,json,pathlib,subprocess
import numpy as np
from faster_whisper import WhisperModel
from crosscheck import lcs_count,token_list,WHISPER_SHA
ROOT=pathlib.Path(__file__).resolve().parent
SAMPLES={'BSB_01_Gen_001_H':[1,3,6,25], 'BSB_19_Psa_119_H':[1,21,84,119,176], 'BSB_40_Mat_025_H':[2,15,17,46], 'BSB_43_Jhn_001_H':[1,21,42,45,51]}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
    assert sha(ROOT/'whisper/model.bin')==WHISPER_SHA
    for file,digest in {
        'config.json':'f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb',
        'tokenizer.json':'929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df',
        'vocabulary.txt':'ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf',
    }.items():assert sha(ROOT/'whisper'/file)==digest

    model=WhisperModel(str(ROOT/'whisper'),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=True)
    records=[]
    for stem,verses in SAMPLES.items():
        d=json.loads((ROOT/'pilot'/(stem+'_words_v2.json')).read_text());p=ROOT/'inputs'/(stem+'.mp3');assert sha(p)==d['audio']['sha256']
        wave=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-f','f32le','-ac','1','-ar','16000','-']),dtype='<f4')
        for v in verses:
            words=d['verses'][str(v)]; c=[w['ctc_candidate'] for w in words if 'ctc_candidate' in w]
            lo=max(0,c[0]['start']-.65) if v!=1 else 0
            hi=min(len(wave)/16000,c[-1]['end']+.65)
            i=int(lo*16000);j=min(len(wave),int(hi*16000));clip=wave[i:j].copy()
            segs,_=model.transcribe(clip,language='en',beam_size=3,temperature=0,condition_on_previous_text=False,word_timestamps=True,vad_filter=False,initial_prompt=None)
            decoded=[];wout=[]
            for seg in segs:
                decoded.append(seg.text.strip())
                wout.extend({'text':w.word,'start':round(w.start+i/16000,4),'end':round(w.end+i/16000,4),'probability':round(w.probability,5)} for w in seg.words or [])
            transcript=' '.join(decoded);expected=d['verse_text'][str(v)]; a=token_list(expected);b=token_list(transcript)
            r={'book':d['book'],'chapter':d['chapter'],'verse':v,'clip_start':round(i/16000,4),'clip_end':round(j/16000,4),'pcm_sha256':hashlib.sha256(clip.astype('<f4').tobytes()).hexdigest(),'expected':expected,'unprompted_transcript':transcript,'canonical_tokens':len(a),'ordered_exact_matches':lcs_count(a,b),'recognized_words':wout,'pilot_aligned_words':sum(w['status']=='aligned' for w in words),'pilot_held_words':[w['text'] for w in words if w['status']!='aligned']}
            records.append(r);print(d['book'],d['chapter'],v,len(a),r['ordered_exact_matches'],r['pilot_aligned_words'],transcript,flush=True)
    (ROOT/'pilot'/'sample-qa.json').write_text(json.dumps({'model_sha':WHISPER_SHA,'method':'Unprompted Whisper base.en re-transcription of automatically sliced verse clips from verified published MP3, 0.65 s margins around CTC candidate spans. Beginning of chapter includes heading. Not human listening or ground truth; sample clips may include adjacent words.','samples':records},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
