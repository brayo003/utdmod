exec(open('run.py').read())
t=time.time()
if sys.argv[1]=='teacher': print('teacher (mean return, recovery at site) with',evaluate(None,True,use_teacher=True),'without',evaluate(None,False,use_teacher=True))
else:
    for spec in sys.argv[1:]:
        if time.time()-t>150: break
        seed_run(int(spec[1:]),spec[0])
print('secs',round(time.time()-t))
