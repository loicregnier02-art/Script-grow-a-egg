# usage: measure.py <video> <fps> <t0> <dur> [step] [name]   (needs ffmpeg; with a name writes sheets/<name>.png, folder must exist)
import sys,subprocess,numpy as np
from PIL import Image
# measure.py video fps t0 dur [strip_step] [name]
v,fps,t0,dur=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
step=int(sys.argv[5]) if len(sys.argv)>5 else 2
name=sys.argv[6] if len(sys.argv)>6 else None
W,H=320,180
p=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-t",str(dur),"-i",v,"-vf",f"scale={W}:{H}","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True)
fr=np.frombuffer(p.stdout,np.uint8).reshape(-1,H,W,3).astype(np.float32)
Y=0.2126*fr[...,0]+0.7152*fr[...,1]+0.0722*fr[...,2]
base=Y[0]
names=["red","orange","yellow","lime","green","teal","cyan","azure","blue","violet","magenta","rose"]
print("frame t  meanY  core3%  chg>40%  bright>200%  sat%  topHue")
for i in range(len(fr)):
    a=fr[i];y=Y[i];mx=a.max(2);mn=a.min(2);sat=(mx-mn)/np.maximum(mx,1)
    core=np.sort(y.ravel())[-int(y.size*0.03):].mean()
    chg=(np.abs(y-base)>40).mean()*100
    br=(y>200).mean()*100
    r,g,b=a[...,0],a[...,1],a[...,2];d=np.maximum(mx-mn,1e-3)
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60
    m=(sat>0.35)&(mx>140)
    hb=np.histogram(h[m],bins=12,range=(0,360))[0] if m.sum()>20 else np.zeros(12)
    top=",".join(names[k] for k in np.argsort(hb)[::-1][:2] if hb[k]>m.size*0.01) if hb.sum() else "-"
    print("%3d %.3f %5.0f %5.0f %5.1f %5.1f %4.0f %s"%(i,t0+i/fps,y.mean(),core,chg,br,m.mean()*100,top))
if name:
    idx=list(range(0,len(fr),step))[:24]
    cols=8;rows=(len(idx)+cols-1)//cols
    sheet=Image.new("RGB",(cols*240,rows*135))
    big=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-t",str(dur),"-i",v,"-vf","scale=240:135","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True).stdout
    bf=np.frombuffer(big,np.uint8).reshape(-1,135,240,3)
    for k,i in enumerate(idx):
        sheet.paste(Image.fromarray(bf[i]),((k%cols)*240,(k//cols)*135))
    sheet.save(f"sheets/{name}.png")
