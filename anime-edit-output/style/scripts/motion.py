import sys, subprocess, numpy as np
V=sys.argv[1]; N=160
raw=subprocess.run(['ffmpeg','-v','error','-i',V,'-vf',f'scale={N}:{N},format=gray','-f','rawvideo','-'],capture_output=True).stdout
f=np.frombuffer(raw,np.uint8).reshape(-1,N,N).astype(np.float32)
win=np.outer(np.hanning(N),np.hanning(N))
def pc(a,b):
    A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win)
    R=A*np.conj(B);R/=np.abs(R)+1e-9;r=np.fft.ifft2(R).real
    y,x=np.unravel_index(r.argmax(),r.shape);pk=r.max()
    if y>N//2:y-=N
    if x>N//2:x-=N
    return x,y,pk
def sharp(a):
    return np.abs(np.diff(a,axis=0)).mean()+np.abs(np.diff(a,axis=1)).mean()
print("t frame dx dy peak diff sharp lum")
for i in range(1,len(f)):
    dx,dy,pk=pc(f[i],f[i-1])
    d=np.abs(f[i]-f[i-1]).mean()
    print(f"{i/60:.3f} {i} {dx*1080/N:+.0f} {dy*1080/N:+.0f} {pk:.2f} {d:.1f} {sharp(f[i]):.1f} {f[i].mean():.0f}")
