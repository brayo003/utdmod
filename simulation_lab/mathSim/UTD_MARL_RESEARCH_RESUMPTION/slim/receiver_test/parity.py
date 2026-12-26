import time
exec(open('fastenv.py').read())
for sender in (True,False):
    e=build(sender); e.pos[0]=PARK; e.pos[1]=(16,17)
    f=Fast(e.grid.state_matrix(),e.resource,(16,17),e.grid._pv)
    r=np.random.RandomState(1); md=mo=0.0; a=1
    for t in range(800):
        if t%20==0: a=int(r.randint(6))
        act=a if (a<2 or t%20<2) else 1
        e.step([REST,act]); tot,_,_=f.step(act)
        md=max(md,abs(tot-e.last_records[1]['total']))
        mo=max(mo,np.abs(f.obs()-e._obs_single(1)[:30]).max())
        assert tuple(e.pos[1])==tuple(f.pos)
    print('sender',sender,'max reward diff',md,'max obs diff',mo)
e=build(True); f=Fast(e.grid.state_matrix(),e.resource,T,e.grid._pv)
t=time.time()
for _ in range(8000): f.step(1)
print('ms/step',(time.time()-t)/8)
S=e.grid.state_matrix()
for d in range(0,6): print(d,'A',round(S[FA,16,16+d],4),'M',round(S[FM,16,16+d],4))
