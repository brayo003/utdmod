#!/usr/bin/env python3
"""Resume S3-G D1 corrected durable-wear establishment on a naturally clear row-1 lane (z=-27.5)."""
import datetime, os, re, subprocess, sys, time
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
EV='/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
OUT=EV+'/scenarios/region_formation_and_durable_wear.txt'
RCON_OUT=EV+'/logs/durable_wear_resume_rcon.txt'
CX,CZ=-1,-2
ZLANE=-27.5
ENV={**os.environ,'DISPLAY':':0'}
logf=open(OUT,'a'); rconf=open(RCON_OUT,'a'); r=Rcon()

def log(s):
    ts=datetime.datetime.now().strftime('%H:%M:%S'); line=f'[{ts}] {s}'
    print(line,flush=True); logf.write(line+'\n'); logf.flush()

def cmd(c,drain=0.03,record=True):
    ts=datetime.datetime.now().strftime('%H:%M:%S'); resp=r.cmd(c,drain=drain)
    if record:
        rconf.write(f'[{ts}] > {c}\n{resp}\n'); rconf.flush()
    return resp

def key(kind,k): subprocess.run(['xdotool',kind,k],env=ENV,check=False)
def release_all():
    for k in ('w','s','space','ctrl'): key('keyup',k)
def find_win():
    ids=subprocess.check_output(['xdotool','search','--name','Minecraft'],env=ENV,text=True).split()
    for wid in ids:
        g=subprocess.check_output(['xdotool','getwindowgeometry','--shell',wid],env=ENV,text=True)
        if 'WIDTH=854' in g and 'HEIGHT=480' in g: return wid
    return ids[-1]
def geom(wid):
    out=subprocess.check_output(['xdotool','getwindowgeometry','--shell',wid],env=ENV,text=True)
    return {k:int(v) for k,v in (line.split('=',1) for line in out.splitlines() if '=' in line)}
def gt():
    m=re.search(r'The time is (\d+)',cmd('time query gametime',0.02,False) or ''); return int(m.group(1)) if m else -1
def wpos():
    m=re.search(r'\[([\-0-9.]+)d, ([\-0-9.]+)d, ([\-0-9.]+)d\]',cmd('data get entity Dev Pos',0.02,False) or '')
    return (float(m.group(1)),float(m.group(2)),float(m.group(3))) if m else (None,None,None)
def cells(ci):
    seg=ci.split('[UTD-CHUNK-SPATIAL]')[-1].split('[UTD')[0].strip()
    return [(int(m.group(1)),m.group(2),float(m.group(3)),float(m.group(4))) for m in re.finditer(r'(\d+)=(\w+):([0-9.]+)/([0-9.]+):\d+',seg)]

def main():
    log('===== RESUME DURABLE WEAR ESTABLISHMENT ON CLEAR LANE z=-27.5 =====')
    wid=find_win(); g=geom(wid); log(f'window geometry {g} win={wid}')
    subprocess.run(['xdotool','windowactivate','--sync',wid],env=ENV,check=False)
    subprocess.run(['xdotool','windowraise',wid],env=ENV,check=False)
    subprocess.run(['xdotool','mousemove',str(g['X']+g['WIDTH']//2),str(g['Y']+g['HEIGHT']//2),'click','1'],env=ENV,check=False)
    time.sleep(0.5); release_all()
    log('tp: '+cmd('tp Dev -13.3 68.2 -27.5 -90 0',0.05).strip())
    time.sleep(0.8)
    log(f'start pos={wpos()} gametime={gt()}')
    ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.04).strip(); log('initial chunkinfo: '+ci)
    log('initial regions: '+cmd('utdserver regions',0.03).strip())
    start_wall=time.time()
    key('keydown','ctrl'); key('keydown','w'); direction='w'
    last_poll=0.0; last_jump=0.0; last_log=0.0; passes=0; corrections=0
    try:
        while True:
            wall=time.time(); elapsed=wall-start_wall
            if wall-last_poll>=0.20:
                last_poll=wall; x,y,z=wpos()
                if x is not None:
                    # stay in naturally clear lane; correct drift/orientation if needed
                    if abs(z-ZLANE)>0.4 or x < -13.6 or x > -2.4 or y < 62.0:
                        corrections+=1
                        cx=max(-13.3,min(-3.0,x))
                        key('keyup','w'); key('keyup','s')
                        cmd(f'tp Dev {cx:.3f} 68.2 {ZLANE} -90 0',0.03)
                        time.sleep(0.08)
                        key('keydown','w'); direction='w'
                        log(f'CORRECTION #{corrections} elapsed={elapsed:.1f}s from=({x:.2f},{y:.2f},{z:.2f}) to=({cx:.2f},68.2,{ZLANE})')
                    elif direction=='w' and x>=-3.0:
                        key('keyup','w'); key('keydown','s'); direction='s'; passes+=1
                    elif direction=='s' and x<=-13.2:
                        key('keyup','s'); key('keydown','w'); direction='w'; passes+=1
            if wall-last_jump>=0.6:
                last_jump=wall; key('keydown','space'); time.sleep(0.05); key('keyup','space')
            if wall-last_log>=10.0:
                last_log=wall
                now=gt(); pos=wpos()
                ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.04).strip(); cs=cells(ci)
                reg=cmd('utdserver regions',0.03).strip()
                mT=re.search(r' T=([0-9.]+)',ci); T=mT.group(1) if mT else '?'
                mreg=re.search(r'regionalIdentity=(\w+)',ci); rid=mreg.group(1) if mreg else '?'
                sel=[c for c in cs if c[0] in (4,5,6,7)]
                log(f'elapsed={elapsed:.1f}s g={now} passes={passes} corrections={corrections} pos={pos} T={T} regionId={rid} cells4_7={sel} regions={reg}')
                if len(sel)==4 and all(c[1]=='ESTABLISHED_ROAD' for c in sel) and sel[1][2]>=300.0 and min(c[2] for c in sel)>=90.0:
                    log(f'ESTABLISHMENT COMPLETE elapsed={elapsed:.1f}s g={now} passes={passes} corrections={corrections}')
                    break
            if elapsed>600:
                log('ESTABLISHMENT TIMEOUT 600s'); break
            time.sleep(0.02)
    finally:
        release_all(); release_all()
    now=gt()
    ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.05).strip()
    log(f'END pos={wpos()} g={now} elapsed={time.time()-start_wall:.1f}s')
    log('final establishment chunkinfo: '+ci)
    log('final establishment regions: '+cmd('utdserver regions',0.03).strip())
    log('===== DURABLE WEAR ESTABLISHMENT RESUME END =====')
if __name__=='__main__': main()
