"""Verify create/restore conflicts do not overwrite or leave a partial index."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,json
import citeharbor as c
d=Path(__file__).resolve().parent
def command(*a):return subprocess.run([sys.executable,'-B',str(d/'citeharbor.py'),*map(str,a)],capture_output=True)
with TemporaryDirectory() as work:
 p=Path(work); target=p/'snapshot'; files=[d/'fixtures/branch.md',d/'fixtures/repair.html']
 def competing(i):return command('build',target,files[i]).returncode
 with ThreadPoolExecutor(2) as pool:assert sorted(pool.map(competing,(0,1)))==[0,2]
 original=target.read_bytes(); assert command('verify',target).returncode==0
 assert command('restore',target,target).returncode==2 and target.read_bytes()==original
 out=p/'restore';assert command('restore',target,out).returncode==0 and out.read_bytes()==original
 assert not list(p.glob('.citeharbor-*'))
 print(json.dumps(dict(create_race=[0,2],restore_same_path=2,restore_exact=True,verified=True)))
