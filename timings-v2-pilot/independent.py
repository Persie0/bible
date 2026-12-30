"""Decode exact chapter MP3s again with a distinct model; no reference text prompt."""
import hashlib,json,pathlib,time,sys,subprocess
import numpy as np
from faster_whisper import WhisperModel
ROOT=pathlib.Path(__file__).resolve().parent
MODEL_SHA='2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
    assert sha(ROOT/'whisper/model.bin')==MODEL_SHA
    for file,digest in {
        'config.json':'f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb',
        'tokenizer.json':'929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df',
        'vocabulary.txt':'ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf',
    }.items():assert sha(ROOT/'whisper'/file)==digest

    model=WhisperModel(str(ROOT/'whisper'),device='cpu',compute_type='int8',cpu_threads=4,num_workers=1,local_files_only=True)
    for a in json.loads((ROOT/'inputs/audio-manifest.json').read_text()):
        p=ROOT/'inputs'/a['name']; assert sha(p)==a['sha256'];out=ROOT/'outputs'/(p.stem+'.whisper.json')
        if out.exists():continue
        from time import monotonic
        st=monotonic();words=[]
        wave=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-f','f32le','-ac','1','-ar','16000','-']),dtype='<f4').copy()
        segments,info=model.transcribe(wave,language='en',beam_size=3,temperature=0,condition_on_previous_text=False,word_timestamps=True,vad_filter=False,initial_prompt=None)
        for seg in segments:
            words.extend({'text':w.word,'start':w.start,'end':w.end,'probability':w.probability} for w in seg.words or [])
            if len(words)%100<20:print(p.name,len(words),seg.end,flush=True)
        out.write_text(json.dumps({'model_sha':MODEL_SHA,'audio_sha':a['sha256'],'language':info.language,'duration':info.duration,'words':words},indent=2)+'\n')
        print(p.name,len(words),'complete in',round(monotonic()-st,2),flush=True)
if __name__=='__main__':main()
