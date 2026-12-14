# usage: evfull.py <video> <fps> <t0> <dur> <label>   (needs ffmpeg): one event summarised in one line
import sys,subprocess,numpy as np
v,fps,t0,dur,label=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
W,H=320,180
p=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-t",str(dur),"-i",v,"-vf",f"scale={W}:{H}","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True)
fr=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3).astype(np.float32)
Y=0.2126*fr[...,0]+0.7152*fr[...,1]+0.0722*fr[...,2]
m=Y.mean((1,2));b=np.median(m[:3]);pk=int(np.argmax(np.abs(m-b)));amp=m[pk]-b
sgn=np.sign(amp);dev=(m-b)*sgn
on=next((i for i in range(len(m)) if dev[i]>0.1*abs(amp)),0)
r90=next((i for i in range(len(m)) if dev[i]>=0.9*abs(amp)),pk)
fl=int((dev>=0.5*abs(amp)).sum())
d50=next((i-pk for i in range(pk,len(m)) if dev[i]<=0.5*abs(amp)),None)
d10=next((i-pk for i in range(pk,len(m)) if dev[i]<=0.1*abs(amp)),None)
base=Y[0]
chg=np.array([(np.abs(Y[i]-base)>40).mean() for i in range(len(m))]);cpk=chg.max()
# visible duration: frames where chg>0.05
vis=int((chg>0.05).sum())
a=fr[pk];mx=a.max(2);mn=a.min(2);sat=(mx-mn)/np.maximum(mx,1);d=np.maximum(mx-mn,1e-3)
r,g,bb=a[...,0],a[...,1],a[...,2]
h=np.where(mx==r,((g-bb)/d)%6,np.where(mx==g,(bb-r)/d+2,(r-g)/d+4))*60
col=(sat>0.35)&(mx>140)
hb=np.histogram(h[col],bins=12,range=(0,360))[0]/max(col.sum(),1) if col.sum()>50 else np.zeros(12)
nm=["red","orange","yellow","lime","green","teal","cyan","azure","blue","violet","magenta","rose"]
tops=[nm[k] for k in np.argsort(hb)[::-1][:3] if hb[k]>0.1]
core=np.sort(Y[pk].ravel())[-int(W*H*0.03):].mean();bgv=np.median(Y[0])
# camera shake: phase correlation shift
def shift(a,b):
    A=np.fft.fft2(a-a.mean());B=np.fft.fft2(b-b.mean());R=A*np.conj(B);R/=np.abs(R)+1e-6;c=np.fft.ifft2(R).real
    i=np.unravel_index(np.argmax(c),c.shape);dy=i[0] if i[0]<H//2 else i[0]-H;dx=i[1] if i[1]<W//2 else i[1]-W;return dx,dy
sh=[0.0]
for i in range(1,len(m)):
    dx,dy=shift(Y[i],Y[i-1]);sh.append(np.hypot(dx,dy))
sh=np.array(sh)
print(f"{label}: fps={fps:.0f} baseY={b:.0f} peakY={m[pk]:.0f} amp={amp:+.0f} onset->peak={pk-on}f/{(pk-on)/fps*1000:.0f}ms rise90={r90-on}f/{(r90-on)/fps*1000:.0f}ms flashframes(>=50%amp)={fl}/{fl/fps*1000:.0f}ms decay50={d50}f decay10={d10}f ({'' if d10 is None else round(d10/fps*1000)}ms) | peak t={t0+pk/fps:.3f} cov(chg>40)={cpk*100:.0f}% bright>200={(Y[pk]>200).mean()*100:.0f}% visible(chg>5%)={vis}f/{vis/fps*1000:.0f}ms | hues={tops} sat%={col.mean()*100:.0f} | coreY={core:.0f} bgY={bgv:.0f} ratio={core/max(bgv,1):.1f} | shake: frames>1.5px={int((sh>1.5).sum())} max={sh.max():.1f}px")
