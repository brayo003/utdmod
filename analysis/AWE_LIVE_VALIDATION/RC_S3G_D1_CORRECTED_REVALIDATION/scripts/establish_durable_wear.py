#!/usr/bin/env python3
"""Reproduce S3-G durable-wear establishment via sustained corridor sprint movement."""
import datetime, os, re, subprocess, sys, time
sys.path.insert(0, '/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime')
from rcon import Rcon
EV='/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION'
OUT=EV+'/scenarios/region_formation_and_durable_wear.txt'
RCON_OUT=EV+'/logs/durable_wear_rcon.txt'
CX,CZ=-1,-2
ENV={**os.environ,'DISPLAY':':0'}
def find_win():
    ids=subprocess.check_output(['xdotool','search','--name','Minecraft'],env=ENV,text=True).split()
    for wid in ids:
        g=subprocess.check_output(['xdotool','getwindowgeometry','--shell',wid],env=ENV,text=True)
        if 'WIDTH=854' in g and 'HEIGHT=480' in g:
            return wid
    return ids[-1]
WIN_ID=find_win()
logf=open(OUT,'a'); rconf=open(RCON_OUT,'a'); r=Rcon()
def log(s):
    ts=datetime.datetime.now().strftime('%H:%M:%S'); line=f'[{ts}] {s}'
    print(line,flush=True); logf.write(line+'\n'); logf.flush()
def cmd(c,drain=0.03):
    ts=datetime.datetime.now().strftime('%H:%M:%S'); resp=r.cmd(c,drain=drain)
    rconf.write(f'[{ts}] > {c}\n{resp}\n'); rconf.flush(); return resp
def key(kind,k): subprocess.run(['xdotool',kind,k],env=ENV,check=False)
def release_all():
    for k in ('w','s','space','ctrl'): key('keyup',k)
def gt():
    m=re.search(r'The time is (\d+)',cmd('time query gametime',0.02) or ''); return int(m.group(1)) if m else -1
def wpos():
    m=re.search(r'\[([\-0-9.]+)d, ([\-0-9.]+)d, ([\-0-9.]+)d\]',cmd('data get entity Dev Pos',0.02) or '')
    return (float(m.group(1)),float(m.group(2)),float(m.group(3))) if m else (None,None,None)
def cells(ci):
    seg=ci.split('[UTD-CHUNK-SPATIAL]')[-1].split('[UTD')[0].strip()
    return [(int(m.group(1)),m.group(2),float(m.group(3)),float(m.group(4))) for m in re.finditer(r'(\d+)=(\w+):([0-9.]+)/([0-9.]+):\d+',seg)]
def geom():
    out=subprocess.check_output(['xdotool','getwindowgeometry','--shell',WIN_ID],env=ENV,text=True)
    d={}
    for line in out.splitlines():
        if '=' in line:
            k,v=line.split('=',1); d[k]=int(v)
    return d
def main():
    log('===== CORRECTED D1 REVALIDATION: DURABLE WEAR ESTABLISHMENT START =====')
    g=geom(); log(f'window geometry {g}')
    subprocess.run(['xdotool','windowactivate','--sync',WIN_ID],env=ENV,check=False)
    subprocess.run(['xdotool','windowraise',WIN_ID],env=ENV,check=False)
    subprocess.run(['xdotool','mousemove',str(g['X']+g['WIDTH']//2),str(g['Y']+g['HEIGHT']//2),'click','1'],env=ENV,check=False)
    time.sleep(0.6); release_all()
    cmd('tp Dev -14.5 68.2 -26.5 -90 0',0.05); time.sleep(1.0)
    log(f'start pos={wpos()} gametime={gt()}')
    ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.04).strip(); log('initial chunkinfo: '+ci)
    log('initial regions: '+cmd('utdserver regions',0.03).strip())
    start_wall=time.time()
    key('keydown','ctrl'); key('keydown','w'); direction='w'
    last_poll=0.0; last_jump=0.0; last_log=0.0; passes=0
    prev_x=None
    try:
        while True:
            wall=time.time(); elapsed=wall-start_wall
            if wall-last_poll>=0.12:
                last_poll=wall; x,y,z=wpos()
                if x is not None:
                    if direction=='w' and x>=-3.0:
                        key('keyup','w'); key('keydown','s'); direction='s'; passes+=1
                    elif direction=='s' and x<=-12.8:
                        key('keyup','s'); key('keydown','w'); direction='w'; passes+=1
            if wall-last_jump>=0.4:
                last_jump=wall; key('keydown','space'); time.sleep(0.05); key('keyup','space')
            if wall-last_log>=10.0:
                last_log=wall
                now=gt(); pos=wpos()
                ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.04).strip(); cs=cells(ci)
                reg=cmd('utdserver regions',0.03).strip()
                mT=re.search(r' T=([0-9.]+)',ci); T=mT.group(1) if mT else '?'
                mreg=re.search(r'regionalIdentity=(\w+)',ci); rid=mreg.group(1) if mreg else '?'
                sel=[c for c in cs if c[0] in (4,5,6,7)]
                log(f'elapsed={elapsed:.1f}s g={now} passes={passes} pos={pos} T={T} regionId={rid} cells4_7={sel} regions={reg}')
                if elapsed>=10 and (int(elapsed)%60)<10:
                    log('chunkinfo_full: '+ci)
                if len(sel)==4 and all(c[1]=='ESTABLISHED_ROAD' for c in sel) and sel[1][2]>=300.0 and min(c[2] for c in sel)>=90.0:
                    log(f'ESTABLISHMENT COMPLETE elapsed={elapsed:.1f}s g={now} passes={passes}')
                    break
            if elapsed>1200:
                log('ESTABLISHMENT TIMEOUT 1200s'); break
            time.sleep(0.02)
    finally:
        release_all(); release_all()
    now=gt()
    ci=cmd(f'utdserver chunkinfo {CX} {CZ}',0.05).strip()
    log(f'END pos={wpos()} g={now} elapsed={time.time()-start_wall:.1f}s')
    log('final establishment chunkinfo: '+ci)
    log('final establishment regions: '+cmd('utdserver regions',0.03).strip())
    log('===== DURABLE WEAR ESTABLISHMENT END =====')
if __name__=='__main__': main()
