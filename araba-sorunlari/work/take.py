import sys, re, json, difflib, numpy as np, soundfile as sf, time
sys.path.insert(0,'work'); from segs import SEG
from supertonic import TTS
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
tts=TTS(auto_download=True); st=tts.get_voice_style(voice_name='M4'); wm=WhisperModel('small',compute_type='int8',cpu_threads=2); sr=tts.sample_rate
N=lambda s:re.sub(r'[^\w]','',s.replace('İ','i').replace('I','ı').lower().replace('â','a')).replace('30','otuz').replace('100','yüz').replace('balanssız','balansız')
for r in sys.argv[1:]:
    t0=time.time(); P=[]; pos=0; out=[]
    for i,(t,g,sp) in enumerate(SEG):
        w,_=tts.synthesize(text=t,voice_style=st,total_steps=10,speed=sp,lang='tr'); x=np.asarray(w).squeeze().astype(np.float32); sf.write(f'work/seg/{i:02d}_{r}.wav',x,sr); out+=[x,np.zeros(int(.3*sr),np.float32)]; P.append((pos,pos+len(x)/sr)); pos+=len(x)/sr+.3
    a=resample_poly(np.concatenate(out),160,441).astype(np.float32); s,_=wm.transcribe(a,language='tr',beam_size=2,word_timestamps=True); W=[(q.word,(q.start+q.end)/2,q.probability) for z in s for q in z.words]; R=[]
    for (t,_,_),(a0,b0) in zip(SEG,P):
        ws=[q for q in W if a0-.15<=q[1]<b0+.15]; h=''.join(q[0] for q in ws).strip(); R.append(dict(h=h,r=round(difflib.SequenceMatcher(a=N(t),b=N(h),autojunk=False).ratio(),3),p=round(float(np.mean([q[2] for q in ws])),3) if ws else 0))
    json.dump(R,open(f'work/seg/r{r}.json','w'),ensure_ascii=False); print('tur',r,round(time.time()-t0),'sn · tam doğru',sum(q['r']>.999 for q in R),'/',len(R),flush=True)
