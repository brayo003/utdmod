exec(open('fastenv.py').read())
e=build(True)
np.savez('snap.npz',S=e.grid.state_matrix(),res=e.resource)
def crop_env(n):
    from accelerated_substrate import AccelGrid
    g=AccelGrid([(x,z) for x in range(n) for z in range(n)])
    c=n//2; S=g.state_matrix().copy(); res=np.full((n,n),100.0)
    S[:]=e.grid.state_matrix()[:,16-c:16+c,16-c:16+c]; res[:]=e.resource[16-c:16+c,16-c:16+c]
    return S,res,g._pv
for n in (16,):
    S,res,pv=crop_env(n); np.savez('crop.npz',S=S,res=res,pv=pv)
    g2=__import__('accelerated_substrate').AccelGrid([(x,z) for x in range(n) for z in range(n)])
    np.savez('blank.npz',S=g2.state_matrix())
