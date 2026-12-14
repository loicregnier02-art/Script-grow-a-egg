# usage: freeze.py <name> <fps>   (reads stats/<name>.npy written by metrics.py): held-frame runs
import sys,numpy as np
n,fps=sys.argv[1],float(sys.argv[2]);df=np.load(f"stats/{n}.npy")[:,6]
runs=[];i=1
while i<len(df):
    if df[i]<0.25:
        j=i
        while j<len(df) and df[j]<0.25:j+=1
        L=j-i
        if 2<=L<=12 and i>=4 and j+4<len(df) and df[i-3:i].mean()>2.5 and df[j:j+3].mean()>2.5:
            runs.append((i,L))
        i=j
    else:i+=1
from collections import Counter
print(n,"freeze runs (motion>2.5 both sides, diff<0.25):",len(runs),"lengths(frames):",sorted(Counter(l for _,l in runs).items()),"ms@fps:",{k:round(k/fps*1000) for k in sorted(set(l for _,l in runs))})
print("  first times:",[round(i/fps,2) for i,_ in runs[:8]])
