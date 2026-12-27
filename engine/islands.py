# Fresh-edit gap search (fresh-edit step 3) per raw take: 10 ms RMS; quiet = under min(-29 dB, local 80th pct - 13 dB);
# islands closer than 0.10 s merge, blips < 40 ms drop; soft start/tail above -48 dB (<=50 ms before, <=80 ms after)
# + 20 ms safety; pieces within 0.1 s merge; snapped to whole source frames (30 fps).
import numpy as np, subprocess as sp, json, sys
FPS=30; SR=48000
def pieces(src,offset=0,limit=None):
    x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-ss',str(offset),'-i',str(src),*(['-t',str(limit)] if limit else []),'-map','0:a:0','-vn','-ac','1','-ar',str(SR),'-f','f32le','-']),np.float32)
    H=480; n=len(x)//H; db=10*np.log10(1e-12+np.mean(x[:n*H].reshape(n,H)**2,axis=1))
    # candidate quiet runs under -29 dB; each run's speech level = 80th pct of the 0.2 s on each side of it;
    # inside the run a frame is quiet when under min(-29, level - 13)
    cand=db<-29; d=np.diff(np.r_[0,cand.astype(int),0]); quiet=np.zeros(n,bool)
    for l,h in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1)):
        side=np.r_[db[max(0,l-20):l],db[h:h+20]]
        ref=np.percentile(side,80) if len(side) else -29
        quiet[l:h]=db[l:h]<min(-29,ref-13)
    sp_=~quiet
    d=np.diff(np.r_[0,sp_.astype(int),0]); isl=[[s,e] for s,e in zip(np.flatnonzero(d==1),np.flatnonzero(d==-1))]
    m=[]
    for s,e in isl:
        if m and s-m[-1][1]<10: m[-1][1]=e
        else: m.append([s,e])
    m=[i for i in m if i[1]-i[0]>=4]
    p=[]
    for s,e in m:
        a=s
        while a>0 and s-a<5 and db[a-1]>-48: a-=1
        b=e
        while b<n and b-e<8 and db[b]>-48: b+=1
        p.append([max(0,a-2),min(n,b+2)])
    mm=[]
    for s,e in p:
        if mm and s-mm[-1][1]<=10: mm[-1][1]=max(mm[-1][1],e)
        else: mm.append([s,e])
    nf=int(round(len(x)/SR*FPS))
    fr=[[int(np.floor(s*0.01*FPS)),min(nf,int(np.ceil(e*0.01*FPS)))] for s,e in mm]
    f2=[]
    for s,e in fr:
        if f2 and s<=f2[-1][1]: f2[-1][1]=max(f2[-1][1],e)
        else: f2.append([s,e])
    return f2, db

