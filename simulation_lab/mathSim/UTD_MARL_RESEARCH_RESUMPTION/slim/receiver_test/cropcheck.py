import numpy as np, time
exec(open('crop.py').read())
f32=np.load('snap.npz')
exec(open('fastenv.py').read())
e=build(True)
for start in [(16,17),(15,15),(19,16)]:
    a=Fast(e.grid.state_matrix(),e.resource,start,e.grid._pv); b=Env(True,(start[0]-8,start[1]-8))
    r=np.random.RandomState(3); md=0; act=1
    for t in range(800):
        if t%25==0: act=int(r.randint(6))
        aa=act if (act<2 or t%25<1) else 1
        md=max(md,abs(a.step(aa)[0]-b.step(aa)))
    print(start,'crop max reward diff',md)
b=Env(True,(8,8)); t=time.time()
for _ in range(8000): b.step(1)
print('ms/step',(time.time()-t)/8)
