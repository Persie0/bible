import os, json, pathlib, hashlib, subprocess, time, sys
import numpy as np
import onnxruntime as ort
ROOT=pathlib.Path(__file__).resolve().parent
MODEL_SHA='02bcb2e690107934e4636ff883a2623f2f4a186530d42594296df87711789202'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def infer(audio,session):
    x=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(audio),'-f','f32le','-ac','1','-ar','16000','-']),dtype='<f4')
    # wav2vec2 convolution has stride 320, receptive field 400. Each
    # contiguous center belongs to one window; overlap is context only.
    n=(len(x)-400)//320+1
    logits=np.empty((n,32),np.float32)
    for start in range(0,n,800):
        end=min(start+800,n); lo=max(0,start-100); hi=min(n,end+100)
        yy=x[lo*320:(hi-1)*320+400].copy()
        yy=(yy-yy.mean())/np.sqrt(yy.var()+1e-7)
        z=session.run(None,{'input_values':yy[None,:]})[0][0]
        if z.shape!=(hi-lo,32):raise ValueError((z.shape,hi-lo))
        logits[start:end]=z[start-lo:end-lo]
        if start%4000==0:print(audio.name,start,n,flush=True)
    assert np.isfinite(logits).all()
    return logits,len(x)
def main():
    m=ROOT/'model/model.int8.onnx';assert sha(m)==MODEL_SHA
    o=ort.SessionOptions();o.intra_op_num_threads=4;o.inter_op_num_threads=1
    s=ort.InferenceSession(str(m),o,providers=['CPUExecutionProvider'])
    for a in json.loads((ROOT/'inputs/audio-manifest.json').read_text()):
        p=ROOT/'inputs'/a['name']; assert sha(p)==a['sha256']
        out=ROOT/'outputs'/(p.stem+'.npz')
        if out.exists():continue
        start=time.monotonic();z,samples=infer(p,s)
        np.savez_compressed(out,logits=z,samples=samples,audio_sha=a['sha256'],model_sha=MODEL_SHA)
        print(p.name,'done',z.shape,'seconds',round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':main()
