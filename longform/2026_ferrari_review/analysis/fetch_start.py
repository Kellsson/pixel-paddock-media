"""fetch OpenF1 data for a race start: python3 fetch_start.py <session_key> <outdir>"""
import json,urllib.request,time,numpy as np,datetime as dt,sys,os
B="https://api.openf1.org/v1"; sk,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
g=lambda u: json.load(urllib.request.urlopen(u,timeout=180))
for ep in ("drivers","laps","position","race_control"):
    json.dump(g(f"{B}/{ep}?session_key={sk}"),open(f"{out}/{ep}.json","w")); time.sleep(1)
L=json.load(open(f"{out}/laps.json"))
t0=min(x['date_start'] for x in L if x['lap_number']==1 and x['date_start'])
T0=dt.datetime.fromisoformat(t0); open(f"{out}/T0.txt","w").write(t0)
a=(T0-dt.timedelta(seconds=40)).strftime("%Y-%m-%dT%H:%M:%S"); b=(T0+dt.timedelta(seconds=200)).strftime("%Y-%m-%dT%H:%M:%S")
arr={}
for d in json.load(open(f"{out}/drivers.json")):
    n=d['driver_number']
    for i in range(4):
        try: X=g(f"{B}/location?session_key={sk}&driver_number={n}&date>{a}&date<{b}");break
        except Exception as e: print(n,e); time.sleep(5)
    arr[f"t{n}"]=np.array([(dt.datetime.fromisoformat(x['date'])-T0).total_seconds() for x in X])
    arr[f"p{n}"]=np.array([[x['x'],x['y']] for x in X],float); time.sleep(0.5)
np.savez_compressed(f"{out}/loc.npz",**arr); print('done',out,t0)
