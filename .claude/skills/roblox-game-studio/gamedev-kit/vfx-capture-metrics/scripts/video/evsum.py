# usage: evsum.py <name> <fps> <t> [t ...]   (reads stats/<name>.npy written by metrics.py): rise/decay at given times
import sys,numpy as np
n,fps=sys.argv[1],float(sys.argv[2]);a=np.load(f"stats/{n}.npy");y=a[:,0]
for ts in sys.argv[3:]:
    i=int(float(ts)*fps)
    b=y[i-1];w=y[i:i+int(fps*1.5)];pk=int(np.argmax(w));P=w[pk]
    amp=P-b
    # rise to 90% of amp
    r=next((k for k in range(len(w)) if w[k]>=b+0.9*amp),pk)
    d50=next((k-pk for k in range(pk,len(w)) if w[k]<=b+0.5*amp),None)
    d20=next((k-pk for k in range(pk,len(w)) if w[k]<=b+0.2*amp),None)
    fl=int((w>=b+0.5*amp).sum())
    print("%s t=%.2f base=%.0f peak=%.0f amp=%.0f | rise90=%df (%.0fms) peak@+%df | frames>=50%%amp=%d (%.0fms) | decay50=%s decay20=%s (frames) | hues/col at peak: hues=%d col%%=%.0f p99=%.0f bright%%=%.0f"%(n,float(ts),b,P,amp,r,r/fps*1000,pk,fl,fl/fps*1000,d50,d20,a[i+pk,5],a[i+pk,4]*100,a[i+pk,1],a[i+pk,2]*100))
