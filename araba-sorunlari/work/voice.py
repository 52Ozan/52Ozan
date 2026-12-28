import sys, json, glob, numpy as np, soundfile as sf
sys.path[:0]=['tools','work']; import timing; from segs import SEG
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
Rs={p[10:-5]:json.load(open(p)) for p in sorted(glob.glob('work/seg/r?.json'))}; sr=44100
def trim(x):
    n=int(.01*sr); e=np.sqrt(np.convolve(x**2,np.ones(n)/n,'same')); on=np.where(e>.035*e.max())[0]; a=max(0,on[0]-int(.03*sr)); b=min(len(x),on[-1]+int(.08*sr)); y=x[a:b].copy(); m=int(.008*sr); y[:m]*=np.linspace(0,1,m); y[-m:]*=np.linspace(1,0,m); return y
def shorten(y,mx):  # parça içindeki uzun sessizlikleri kısalt (konuşmaya dokunmaz)
    n=int(.01*sr); e=np.sqrt(np.convolve(y**2,np.ones(n)/n,'same')); q=e<.03*e.max(); out=[]; i=0
    while i<len(y):
        j=i
        while j<len(y) and q[j]==q[i]: j+=1
        if q[i] and (j-i)/sr>mx: h=int(mx*sr/2); out+=[y[i:i+h],y[j-h:j]]
        else: out.append(y[i:j])
        i=j
    return np.concatenate(out)
out=[np.zeros(int(.1*sr))]; pos=len(out[0])/sr; B=[]
for i,(t,g,_) in enumerate(SEG):
    k=max(Rs,key=lambda r:(Rs[r][i]['r'],Rs[r][i]['p'])); q=Rs[k][i]; x,_=sf.read(f'work/seg/{i:02d}_{k}.wav'); x=trim(x); x=shorten(x,.22); x=x*.09/np.sqrt((x[np.abs(x)>.012]**2).mean())
    print(f"{i:02d}{k} {q['r']:.2f}/{q['p']:.2f} {len(x)/sr:.2f}sn [{t}] {'' if q['r']>.999 else '-> '+q['h']}"); G=np.zeros(int(g*sr)); B.append((pos,pos+len(x)/sr,len(t.split()))); out+=[x,G]; pos+=(len(x)+len(G))/sr
y=np.concatenate(out); pk=np.abs(y).max(); y=np.tanh(y/pk*1.4)/np.tanh(1.4)*.9 if pk>.95 else y; sf.write('work/voice.wav',y,sr)
wm=WhisperModel('small',compute_type='int8',cpu_threads=4); segs,_=wm.transcribe(resample_poly(y,160,441).astype(np.float32),language='tr',word_timestamps=True,beam_size=3); toks=[(w.word.strip(),w.start,w.end) for s in segs for w in s.words]
sw=timing.script_words(open('script.txt',encoding='utf-8').read()); assert len(sw)==sum(b[2] for b in B),(len(sw),sum(b[2] for b in B))
W=[]; i=0
for a,b,n in B:   # her parçayı kendi içinde hizala, sınırlarını kesin bilinen zamanlara oturt
    tk=[t for t in toks if a-.12<=(t[1]+t[2])/2<b+.12] or [('x',a,b)]; ww=timing.match(sw[i:i+n],tk); ww[0]['s']=a+.03
    for k in range(n):
        ww[k]['s']=min(max(ww[k]['s'],a+.03),b-.08*(n-k)); 
        if k: ww[k]['s']=max(ww[k]['s'],ww[k-1]['s']+.08); ww[k-1]['e']=min(max(ww[k-1]['e'],ww[k-1]['s']+.05),ww[k]['s'])
    ww[-1]['e']=b-.06; W+=ww; i+=n
# "tık tık tık": enerji tepelerinden
a,b,_=B[3]; z=y[int(a*sr):int(b*sr)]; n=int(.03*sr); e=np.sqrt(np.convolve(z**2,np.ones(n)/n,'same')); on=[]; th=.25*e.max(); last=-1
for j in range(1,len(e)):
    if e[j]>=th>e[j-1] and (not on or j/sr-on[-1]>.12): on.append(j/sr)
print('tık başlangıçları',[round(a+o,2) for o in on])
if len(on)==3:
    for k in range(3): W[9+k]['s']=a+on[k]; W[9+k]['e']=a+(on[k+1] if k<2 else b-a)-.02
for w in W: w['s']=round(float(w['s']),3); w['e']=round(float(w['e']),3)
json.dump(W,open('work/words.json','w',encoding='utf-8'),ensure_ascii=False); print('SÜRE %.2f'%(len(y)/sr)); print('SON TANIMA:',' '.join(t[0] for t in toks)); print(' '.join(f"{i}:{w['w']}@{w['s']}" for i,w in enumerate(W)))
