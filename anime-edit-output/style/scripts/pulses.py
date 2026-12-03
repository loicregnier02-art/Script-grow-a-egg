import sys, subprocess, numpy as np
sr=22050; a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True).stdout,np.int16).astype(np.float32)/32768
h=220; e=np.sqrt(np.convolve(a**2,np.ones(h)/h,'same'))[::h]; t=np.arange(len(e))*h/sr
d=np.maximum(0,np.diff(e)); 
for s in np.arange(7.3,14,0.65):
    m=(t[1:]>=s)&(t[1:]<s+0.65); i=np.argmax(d*m); print(f"{t[1:][i]:.2f}", end=" ")
print()
