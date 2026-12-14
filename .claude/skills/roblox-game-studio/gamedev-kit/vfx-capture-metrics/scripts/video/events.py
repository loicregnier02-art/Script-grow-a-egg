# usage: events.py <name> <fps>   (reads stats/<name>.npy written by metrics.py): flash candidates
import sys,numpy as np
n,fps=sys.argv[1],float(sys.argv[2]);a=np.load(f"stats/{n}.npy")
y,p99,sat,dark,col,hues,diff=a.T
print(n,len(y),"frames",len(y)/fps,"s")
print("mean luma %.1f, p99 mean %.1f, hue-count mean %.2f, colored cov mean %.3f"%(y.mean(),p99.mean(),hues.mean(),col.mean()))
cuts=np.where(diff>np.percentile(diff,99.5))[0]
print("n big-diff frames (>p99.5=%.1f):"%np.percentile(diff,99.5),len(cuts))
# flash: luma jump vs median of previous 6 frames
ev=[]
for i in range(6,len(y)-10):
    base=np.median(y[i-6:i-1])
    pk=y[i:i+4].max()
    if pk-base>22 and y[i]-y[i-1]>12:
        # duration until back within 40% of rise
        thr=base+0.4*(pk-base);j=i+int(np.argmax(y[i:i+4]))
        k=j
        while k<len(y)-1 and y[k]>thr and k-j<30:k+=1
        ev.append((i,base,pk,k-j,diff[i]))
last=-99;out=[]
for e in ev:
    if e[0]-last>fps*0.5:out.append(e);last=e[0]
print("flash candidates (t,base,peak,decay_frames,diff):",len(out))
for e in out[:40]:print("  t=%.2fs f=%d base=%.0f peak=%.0f decay=%df diffIn=%.0f"%(e[0]/fps,e[0],e[1],e[2],e[3],e[4]))
