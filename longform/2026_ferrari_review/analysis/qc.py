import numpy as np,json,sys
for D in sys.argv[1:]:
    L=np.load(f'{D}/loc.npz'); dr={x['driver_number']:x['name_acronym'] for x in json.load(open(f'{D}/drivers.json'))}
    bad=[]
    for n,c in dr.items():
        t,p=L[f't{n}'],L[f'p{n}']*0.1; m=(t>-1)&(t<40)&(np.abs(p).sum(1)>0); t,p=t[m],p[m]
        if len(t)<20: continue
        # 1 s window speeds
        sp=[]
        for i in range(len(t)):
            j=np.searchsorted(t,t[i]+1.0)
            if j<len(t): sp.append(np.hypot(*(p[j]-p[i]))/(t[j]-t[i]))
        sp=np.array(sp); 
        # frozen spans
        ch=np.r_[True,np.any(np.diff(p,axis=0)!=0,axis=1)]; tc=t[ch]; gap=np.diff(tc).max() if len(tc)>1 else 99
        moving_from=t[np.argmax(np.hypot(*(p-p[0]).T)>3)]
        if sp.max()>95 or gap>1.2: bad.append((c,round(sp.max()*3.6),round(gap,2)))
    print(D,'glitches:',bad)
