"""Fetch exact licensed sources for the pilot, verify bytes, never publish."""
import json,hashlib,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
CTC='https://huggingface.co/MixDirective/wav2vec2-base-960h-onnx/resolve/0d4c5dd9249432d9c415ee33d53cad7a28159690/'
WHISPER='https://huggingface.co/Systran/faster-whisper-base.en/resolve/3d3d5dee26484f91867d81cb899cfcf72b96be6c/'
MODEL_FILES={
    'model/model.int8.onnx':(CTC+'model.int8.onnx','02bcb2e690107934e4636ff883a2623f2f4a186530d42594296df87711789202'),
    'model/vocab.json':(CTC+'vocab.json','b59065abf6bd25e5639a49a8223e4f7384a8c44c0284d06a6e841c7d5d6e0019'),
    'model/LICENSE':(CTC+'LICENSE','cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30'),
    'model/README.md':(CTC+'README.md','77364b309813860c616e529ee984a70c457e8e70ecd9a6bd442aa68c2626cfef'),
    'whisper/model.bin':(WHISPER+'model.bin','2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef'),
    'whisper/README.md':(WHISPER+'README.md','0360e1518671daf4064d44121ad1c4bbb0446dd5b0f8c724c8d3132fd33a1540'),
    'whisper/config.json':(WHISPER+'config.json','f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb'),
    'whisper/tokenizer.json':(WHISPER+'tokenizer.json','929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df'),
    'whisper/vocabulary.txt':(WHISPER+'vocabulary.txt','ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf'),
    'inputs/bsb.txt':('https://bereanbible.com/bsb.txt','2ac3af1de52d4e68261cba91d85c320b7eadc6560e830d99e591767b8ff5ca96'),
}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(path,url,expected):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        if digest(p)!=expected:raise ValueError(f'Existing input differs from pinned SHA256: {path}')
    else:
        tmp=p.with_name(p.name+'.part')
        try:
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','300',url,'-o',str(tmp)],check=True)
            if digest(tmp)!=expected:raise ValueError(f'Download differs from pinned SHA256: {path}')
            tmp.replace(p)
        finally:tmp.unlink(missing_ok=True)
    print(path,'verified')
def main():
    for path,(url,expected) in MODEL_FILES.items():get(path,url,expected)
    for n in ('audio','v1'):
        for entry in json.loads((ROOT/'inputs'/f'{n}-manifest.json').read_text()):
            name=entry['name']
            if pathlib.Path(name).name!=name:raise ValueError('invalid asset basename')
            get('inputs/'+name,entry['url'],entry['sha256'])
    (ROOT/'outputs').mkdir(exist_ok=True)
if __name__=='__main__':main()
