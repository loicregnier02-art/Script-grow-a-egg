# usage: cand.py <name> <fps>   (reads stats/<name>.npy written by metrics.py): hits after a quiet stretch
import sys,numpy as np
n,fps=sys.argv[1],float(sys.argv[2]);a=np.load(f"stats/{n}.npy");y=a[:,0];df=a[:,6]
# cut-ish frames: diff > 35 where next frames settle -> flag; events: rise >=18 within 3 frames with preceding quiet (diff<8 for 4 frames)
out=[];last=-999
for i in range(5,len(y)-20):
    if df[i-4:i].max()<10 and y[i:i+3].max()-y[i-1]>=18 and i-last>fps:
        pk=i+int(np.argmax(y[i:i+12]));out.append((i,y[i-1],y[pk],pk-i,df[i]));last=i
print(n,len(out),"events (quiet-before, rise>=18)")
for i,b,p,r,d in out[:25]:print("  t=%.2f f=%d base=%.0f peak=%.0f rise=%df diff=%.0f"%(i/fps,i,b,p,r,d))
