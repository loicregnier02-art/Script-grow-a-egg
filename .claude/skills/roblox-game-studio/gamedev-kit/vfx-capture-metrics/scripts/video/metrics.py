import sys,subprocess,numpy as np,colorsys
# usage: metrics.py <video> stats/<name>.npy [start dur]   (needs ffmpeg): per-frame stats for the readers in this folder
v,out=sys.argv[1],sys.argv[2]
W,H=320,180
args=["ffmpeg","-v","error"]
if len(sys.argv)>3: args+=["-ss",sys.argv[3],"-t",sys.argv[4]]
args+=["-i",v,"-vf",f"scale={W}:{H}","-pix_fmt","rgb24","-f","rawvideo","-"]
p=subprocess.Popen(args,stdout=subprocess.PIPE)
rows=[];prev=None
fs=W*H*3
while True:
    b=p.stdout.read(fs)
    if len(b)<fs:break
    a=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)
    y=0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
    mx=a.max(2);mn=a.min(2);sat=(mx-mn)/np.maximum(mx,1)
    # hue
    r,g,bb=a[...,0],a[...,1],a[...,2];d=np.maximum(mx-mn,1e-3)
    h=np.where(mx==r,((g-bb)/d)%6,np.where(mx==g,(bb-r)/d+2,(r-g)/d+4))*60
    colored=(sat>0.35)&(mx>140)
    hb=np.histogram(h[colored],bins=12,range=(0,360))[0]/y.size
    hues=int((hb>0.01).sum())
    diff=0 if prev is None else float(np.abs(y-prev).mean())
    prev=y
    rows.append([y.mean(),np.percentile(y,99),(y>235).mean(),(y<30).mean(),colored.mean(),hues,diff])
np.save(out,np.array(rows))
print(len(rows))
