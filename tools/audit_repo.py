#!/usr/bin/env python3
"""Prove all upstream payload files survived install, Git ignore rules and (optionally) Git/LFS checkout."""
import argparse, hashlib, os, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--require-tracked',action='store_true',help='also require every path in the Git index, executable mode and LFS integrity')
a=ap.parse_args()
manifest=root/'tools'/'engine-package.sha256'
if not manifest.is_file(): sys.exit('No vendor manifest. Run on a prepared checkout with tools/engine-package.sha256.')
entries={}
for line in manifest.read_text().splitlines():
 sha,rel=line.split('  ',1); p=Path(rel)
 if p.is_absolute() or '..' in p.parts or len(sha)!=64 or 'engine/linux/'+rel in entries:sys.exit('Invalid or duplicate manifest entry: '+rel)
 entries['engine/linux/'+rel]=sha

def git(*args, data=None, codes=(0,)):
 p=subprocess.run(['git',*args],cwd=root,input=data,stdout=subprocess.PIPE)
 if p.returncode not in codes: raise SystemExit('git '+args[0]+' failed: '+str(p.returncode))
 return p.stdout

def z(data):return list(filter(None, data.decode().split('\0')))
required=list(entries)+[str(p.relative_to(root)) for p in (root/'GameProject'/'Content').rglob('*') if p.is_file()]
required += ['GameProject/GameProject.flaxproj','GameProject/Source/Game.Target.cs','GameProject/Source/GameEditor.Target.cs','GameProject/Source/GameTarget.Build.cs','GameProject/Source/GameEditorTarget.Build.cs','GameProject/Source/Game/Game.Build.cs','GameProject/Source/Game/Bootstrap.cs']
paths=('\0'.join(required)+'\0').encode(); errors=[]
for p in z(git('check-ignore','--no-index','-z','--stdin',data=paths,codes=(0,1))):
 if a.require_tracked or not p.startswith('engine/'):errors.append('required path ignored: '+p)
large=[];nbytes=0
for rel, expected in entries.items():
 p=root/rel
 if not p.is_file(): errors.append('missing file (also run git lfs pull): '+rel);continue
 if p.stat().st_size>=50*1024*1024:large.append(rel)
 nbytes+=p.stat().st_size
 with p.open('rb') as f:
  h=hashlib.sha256()
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 if h.hexdigest()!=expected:errors.append('SHA-256 mismatch (LFS pointer instead of file?): '+rel)
attr=z(git('check-attr','-z','--stdin','filter',data=paths)); attrs={p:v for p,k,v in zip(attr[::3],attr[1::3],attr[2::3])}
for p in large:
 if attrs.get(p)!='lfs': errors.append('file >=50 MiB lacks LFS rule: '+p)
execs=['engine/linux/Binaries/Editor/Linux/Release/FlaxEditor','engine/linux/Binaries/Tools/Flax.Build']
for p in execs:
 if not os.access(root/p,os.X_OK):errors.append('not executable: '+p)
if a.require_tracked:
 stage={s.partition('\t')[2]:s.partition(' ')[0] for s in z(git('ls-files','--stage','-z'))}
 for p in required:
  if p not in stage:errors.append('absent from Git index: '+p)
 for p in execs:
  if stage.get(p)!='100755':errors.append('missing Git executable bit: '+p)
 trackedlfs=set(git('-c','core.quotepath=false','lfs','ls-files','--name-only').decode().splitlines())
 for p,v in attrs.items():
  if v=='lfs' and p not in trackedlfs:errors.append('not stored as LFS in Git index: '+p)
 git('lfs','fsck','--objects')
print(f'engine files: {len(entries)}; original bytes: {nbytes}; checked paths: {len(required)}; files >=50 MiB: {len(large)}; LFS attributes: {sum(v=="lfs" for v in attrs.values())}; tracked check: {a.require_tracked}')
if errors:
 print('\n'.join(errors[:40]),file=sys.stderr);raise SystemExit(f'FAILED: {len(errors)} issue(s)')
print('PASS')
