#!/usr/bin/env python3
"""Launch the actual headless Linux editor; require it to initialize and load the project's compiled C# module."""
import os, signal, subprocess, sys, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
editor=root/'engine/linux/Binaries/Editor/Linux/Release/FlaxEditor'
if not os.access(editor,os.X_OK):sys.exit('Linux editor missing/not executable. See AGENT_GUIDE.md.')
state=root/'.flax-stage';state.mkdir(exist_ok=True)
env=dict(os.environ,DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1')
local_sdk=state/'dotnet'; sysroot=state/'apt/sysroot/usr'
if (local_sdk/'dotnet').is_file():
 env['DOTNET_ROOT']=str(local_sdk);env['PATH']=str(local_sdk)+os.pathsep+env.get('PATH','')
if (sysroot/'bin/clang').is_file():
 env['PATH']=str(sysroot/'bin')+os.pathsep+env['PATH'];env['LD_LIBRARY_PATH']=str(sysroot/'lib/x86_64-linux-gnu')+os.pathsep+env.get('LD_LIBRARY_PATH','')
for key,d in {'XDG_RUNTIME_DIR':'run-smoke','XDG_CONFIG_HOME':'cfg-smoke','XDG_DATA_HOME':'data-smoke','XDG_CACHE_HOME':'cache-smoke','DOTNET_CLI_HOME':'dotnet-home'}.items():
 p=state/d;p.mkdir(mode=0o700,parents=True,exist_ok=True);env[key]=str(p)
log=state/'logs'/'headless-linux.txt';log.parent.mkdir(exist_ok=True)
known_logs=set((root/'GameProject/Logs').glob('Log_*.txt'))
ready=False
with log.open('wb') as out:
 proc=subprocess.Popen([str(editor),'-project','GameProject','-headless','-mute','-null','-std'],cwd=root,env=env,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
 try:
  end=time.monotonic()+120
  while time.monotonic()<end:
   data=log.read_bytes()
   # Linux stdout is block-buffered with no terminal. Use only a newly created log from this launch.
   for fresh in set((root/'GameProject/Logs').glob('Log_*.txt'))-known_logs:
    data+=fresh.read_bytes().replace(b"\x00",b"")
   if b'Assembly Game.CSharp loaded' in data and b'Editor end init' in data: ready=True;break
   if proc.poll() is not None:break
   time.sleep(.2)
 finally:
  if proc.poll() is None:
   # This probe validates editor readiness, not a game's own exit code; the headless editor has no GUI close button.
   os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(8)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
dll=root/'GameProject/Binaries/GameEditorTarget/Linux/x64/Release/Game.CSharp.dll'
if not ready or not dll.is_file() or b'Bootstrap' not in dll.read_bytes():sys.exit('Editor/C# smoke FAILED. See '+str(log))
print('PASS: Linux headless editor initialized and loaded the compiled Game.CSharp.dll containing Bootstrap.')
