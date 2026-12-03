import sys, subprocess, numpy as np
V=sys.argv[1]; sr=22050
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',V,'-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True).stdout,np.int16).astype(np.float32)/32768
hop=512; n=1024
fr=np.lib.stride_tricks.sliding_window_view(a,n)[::hop]*np.hanning(n)
S=np.abs(np.fft.rfft(fr,axis=1))
rms=np.sqrt((fr**2).mean(1))[1:]
flux=np.maximum(0,np.diff(np.log1p(S*10),axis=0)).sum(1)
flux=(flux-flux.mean())/flux.std()
t=np.arange(len(flux))*hop/sr
# peaks
pk=[i for i in range(2,len(flux)-2) if flux[i]==flux[i-2:i+3].max() and flux[i]>1.5]
print("onsets(s):"," ".join(f"{t[i]:.2f}({flux[i]:.1f})" for i in pk))
# tempo via autocorrelation
f=flux-flux.mean(); ac=np.correlate(f,f,'full')[len(f)-1:]
fps=sr/hop; lags=np.arange(len(ac))/fps
m=(lags>0.3)&(lags<1.5); i=np.argmax(ac*m); print("tempo est BPM:",60/lags[i], "alt", [round(60/lags[j],1) for j in np.argsort(-(ac*m))[:8]])
# loudness per 0.5s
print("rms dB per 0.5s:"," ".join(f"{20*np.log10(rms[(t>=s)&(t<s+.5)].mean()+1e-9):.0f}" for s in np.arange(0,14,0.5)))
# spectral centroid per 1s
freqs=np.fft.rfftfreq(n,1/sr); S=S[1:]; c=(S*freqs).sum(1)/(S.sum(1)+1e-9)
print("centroid Hz per 1s:"," ".join(f"{c[(t>=s)&(t<s+1)].mean():.0f}" for s in range(14)))
