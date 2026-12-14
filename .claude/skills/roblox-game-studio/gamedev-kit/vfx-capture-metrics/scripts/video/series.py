# usage: series.py <name> <fps> <t0> <t1>   (reads stats/<name>.npy written by metrics.py): per-frame rows
import sys,numpy as np
n,fps,t0,t1=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
a=np.load(f"stats/{n}.npy")
for i in range(int(t0*fps),min(int(t1*fps),len(a))):
    y,p99,br,dk,col,hu,df=a[i]
    print("f%d t=%.3f Y=%.0f p99=%.0f bright%%=%.0f dark%%=%.0f col%%=%.0f hues=%d diff=%.0f"%(i,i/fps,y,p99,br*100,dk*100,col*100,hu,df))
