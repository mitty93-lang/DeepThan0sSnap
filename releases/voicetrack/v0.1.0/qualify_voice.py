"""Actual shipped synthesis/recovery plus an independent local ASR observation."""
import hashlib,json,re,subprocess,sys,tempfile,wave
from pathlib import Path
from pocketsphinx import Decoder
d=Path(__file__).resolve().parent
fixture=d/(sys.argv[1] if len(sys.argv)>1 else 'cues.json')
voice=sys.argv[2] if len(sys.argv)>2 else 'slt'
def cli(script,*args,fail=False):
    r=subprocess.run([sys.executable,'-B',str(d/script),*map(str,args)],capture_output=True)
    assert r.returncode==(2 if fail else 0),r.stderr
    return r.stdout
def edit(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        n=[i]
        for j,y in enumerate(b,1):n.append(min(p[j]+1,n[-1]+1,p[j-1]+(x!=y)))
        p=n
    return p[-1]
with tempfile.TemporaryDirectory() as wd:
    p=Path(wd);wav=p/'audio.wav';rec=p/'composition.json'
    rec.write_bytes(cli('voicetrack.py',fixture,wav,'--voice',voice))
    rs=json.loads(rec.read_bytes()); cues=json.loads((fixture).read_bytes());rows=[]
    for i,c in enumerate(cues):
        target=p/f'cue-{i}.wav'
        cli('recover.py',wav,rec,i,target)
        with wave.open(str(target)) as s:b=s.readframes(s.getnframes())
        assert hashlib.sha256(b).hexdigest()==rs['cues'][i]['pcm_sha256']
        assert rs['cues'][i]['start_frame']==c['start_ms']*16
        assert rs['cues'][i]['window_end_frame']==c['end_ms']*16
        assert any(b) and len(b)//2==rs['cues'][i]['speech_frames']
        engine=Decoder(samprate=16000,loglevel='ERROR')
        engine.start_utt();engine.process_raw(b,False,True);engine.end_utt()
        hypothesis=engine.hyp().hypstr if engine.hyp() else ''
        expected=re.findall(r'[a-z]+',c['text'].lower());candidate=re.findall(r'[a-z]+',hypothesis.lower())
        rows.append(dict(cue=i,expected=' '.join(expected),recognized=hypothesis,word_errors=edit(expected,candidate),words=len(expected),exact_pcm=True))
    bad=p/'bad.wav';b=bytearray(wav.read_bytes());b[-1]^=1;bad.write_bytes(b)
    invalid=p/'bad-output.wav';cli('recover.py',bad,rec,0,invalid,fail=True);assert not invalid.exists()
    cli('recover.py',wav,rec,99,invalid,fail=True);assert not invalid.exists()
    cli('recover.py',wav,rec,0,p/'cue-0.wav',fail=True)
    malformed=p/'wrong.json';wrong=json.loads(rec.read_bytes())
    wrong['cues'][0]['speech_frames']=wrong['frames']+1
    malformed.write_text(json.dumps(wrong))
    cli('recover.py',wav,malformed,0,invalid,fail=True);assert not invalid.exists()
    overlap=p/'overlap.json';copy=[dict(c) for c in cues];copy[1]['start_ms']=copy[0]['end_ms']-1
    overlap.write_text(json.dumps(copy))
    cli('voicetrack.py',overlap,invalid,fail=True);assert not invalid.exists()
    too_many=p/'limit.json';too_many.write_text(json.dumps([cues[0]]*65))
    cli('voicetrack.py',too_many,invalid,fail=True);assert not invalid.exists()
    cli('voicetrack.py',d/'overrun.json',invalid,fail=True);assert not invalid.exists()
    bad=p/'voice.wav';r=subprocess.run([sys.executable,'-B',str(d/'voicetrack.py'),str(fixture),str(bad),'--voice','kal'],capture_output=True);assert r.returncode==2 and not bad.exists()
    print(json.dumps(dict(voice=voice,evaluator='PocketSphinx 5.0.4 unprompted local default English',rows=rows,negative_checks=8),indent=2))
