"""Copy one speaker channel from stereo PCM WAV to local mono WAV, without resampling."""
import argparse,hashlib,json,os,sys,tempfile,wave
from pathlib import Path
MAX_BYTES=128<<20
def inspect(src,out,ch,expect):
    if src.stat().st_size>MAX_BYTES:raise ValueError('source exceeds 128 MiB')
    with src.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
        if expect!=digest:raise ValueError('input SHA-256 mismatch')
        f.seek(0)
        with wave.open(f,'rb') as reader:
            w,hz,frames=reader.getsampwidth(),reader.getframerate(),reader.getnframes()
            if reader.getnchannels()!=2 or w not in (1,2,3,4) or not 8000<=hz<=192000 or not 1<=frames<=MAX_BYTES//(2*w):
                raise ValueError('expected bounded stereo integer PCM 8–192 kHz WAV')
            with tempfile.TemporaryDirectory(prefix='channel-',dir=out.parent) as td:
                dest=Path(td)/'output.wav'
                data_hash=hashlib.sha256()
                with wave.open(str(dest),'wb') as mono:
                    mono.setparams((1,w,hz,frames,'NONE','not compressed'))
                    left=frames
                    while left:
                        n=min(left,8192)
                        raw=reader.readframes(n)
                        if len(raw)!=n*2*w:raise ValueError('truncated PCM')
                        sample=bytearray(n*w)
                        # Byte lanes retain signed sample representation at every supported width.
                        for byte in range(w):
                            start=ch*w+byte
                            sample[byte::w]=raw[start::(2*w)]
                        data_hash.update(sample)
                        mono.writeframesraw(sample)
                        left-=n
                if frames*w%2:
                    # RIFF pads odd chunks without including the pad in the data length.
                    with dest.open('r+b') as padded:
                        size=padded.seek(0,2)
                        padded.write(bytes([0]))
                        padded.seek(4)
                        padded.write((size+1-8).to_bytes(4,'little'))
                with dest.open('rb') as written: out_hash=hashlib.file_digest(written,'sha256').hexdigest()
                os.link(dest,out)
    return dict(input_sha256=digest,output_sha256=out_hash,output_pcm_sha256=data_hash.hexdigest(),
        channel='left' if ch==0 else 'right',frames=frames,rate_hz=hz,sample_width_bytes=w)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stereo',type=Path);p.add_argument('mono',type=Path)
    p.add_argument('--channel',choices=('left','right'),required=True);p.add_argument('--input-sha256',required=True)
    a=p.parse_args()
    try:
        print(json.dumps(inspect(a.stereo,a.mono,int(a.channel=='right'),a.input_sha256),indent=2));return 0
    except (OSError,ValueError,EOFError,wave.Error) as e:
        print(f'ChannelExtract: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
