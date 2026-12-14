import sys,subprocess,numpy as np
from PIL import Image,ImageDraw
# usage: strip.py out.png video fps step t0 [video fps step t0]...   (needs ffmpeg) 24 frames each, 12 cols x 2 rows @160x90
out=sys.argv[1];args=sys.argv[2:]
rows=[]
for k in range(0,len(args),4):
    v,fps,step,t0=args[k],float(args[k+1]),int(args[k+2]),float(args[k+3])
    dur=24*step/fps+0.05
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-t",str(dur),"-i",v,"-vf","scale=160:90","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True).stdout
    fr=np.frombuffer(raw,np.uint8).reshape(-1,90,160,3)
    im=Image.new("RGB",(12*160,2*90))
    d=ImageDraw.Draw(im)
    for j in range(24):
        i=j*step
        if i>=len(fr):break
        im.paste(Image.fromarray(fr[i]),((j%12)*160,(j//12)*90))
        d.text(((j%12)*160+3,(j//12)*90+3),"%.2f"%(t0+i/fps),fill=(255,255,0))
    d.text((3,176-12),v.split('/')[-1],fill=(0,255,0))
    rows.append(im)
sheet=Image.new("RGB",(1920,180*len(rows)))
for i,r in enumerate(rows):sheet.paste(r,(0,180*i))
sheet.save(out)
