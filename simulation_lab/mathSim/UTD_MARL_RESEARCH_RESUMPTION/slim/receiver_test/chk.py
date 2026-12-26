import numpy as np
exec(open('crop.py').read())
def run(seq,sender=True,start=(8,8)):
    e=Env(sender,start); out=[]
    for a in seq:
        if e.t>=800: break
        out.append(round(e.macro(a),1))
    return round(sum(out),1),out
print('on site, all rest',run([1]*8))
print('harvest block then rest',run([0]+[1]*8))
print('rest,harvest,rest...',run([1,0]+[1]*8))
print('all harvest',run([0]*32)[0])
e=Env(True,(8,8))
for k in range(8): 
    e.macro(1); print(e.t,'A',round(e.S[FA,8,8],4),'M',round(e.S[FM,8,8],3),end='; ')
