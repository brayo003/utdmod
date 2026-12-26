import numpy as np, pickle
exec(open('crop.py').read())
src=open('train.py').read(); exec(src[src.index('def fwd'):src.index('def back')]); exec(src[src.index('def soft'):src.index('ck=')])
pi=pickle.load(open('ck_A0.pkl','rb'))[0]
for start in [(8,8),TRAIN[0]]:
    e=Env(True,start); print('start',start)
    for i in range(6):
        p=soft(3*np.tanh(fwd(pi,e.obs()[None])[0]/3))[0]; a=int(p.argmax()); print(' t',e.t,'pos',e.pos,'p',p.round(3),'a',a,'r',round(e.macro(a),2))
