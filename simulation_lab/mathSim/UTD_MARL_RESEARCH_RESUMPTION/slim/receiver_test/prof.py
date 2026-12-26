exec(open('probe.py').read().split('t0=time.time()')[0])
import cProfile,pstats
e=build(True,10)
cProfile.run('for _ in range(300): e.step([REST,REST])','p.out')
pstats.Stats('p.out').sort_stats('tottime').print_stats(8)
def after(seq):
    e=build(True); e.pos[0]=PARK; e.pos[1]=T
    for _ in range(200): e.step([REST,REST])
    e.step([REST,H])
    for k in range(1,600):
        e.step([REST,REST])
        if e.last_records[1]['recovery_eligible']: return k
print('steps to regain eligibility after ONE harvest:',after(None))
r=np.random.RandomState(0)
print('random harvest/rest at site, p(H)=1/6:',run(True,'sender_site',lambda t,e:H if r.rand()<1/6 else REST))
