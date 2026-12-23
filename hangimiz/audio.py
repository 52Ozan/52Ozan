"""Ses: tempo = yorunge. Notalar her pi/4 (sonra pi/8) yorunge fazinda bir calar; birlesme sesi kutlecekim dalgasi cirpintisidir (f ~ tau^-3/8)."""
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d
SR=48000; DUR=82.2; TC=52.; T2=13.6; TAU0=TC-T2; W0=.20; PW=.8; n=int(DUR*SR); rng=np.random.default_rng(3); T=np.arange(n)/SR
A=np.zeros((n,2)); Aw=np.zeros((n,2)); B=np.zeros((n,2)); Bw=np.zeros((n,2))      # A: birlesmeye kadar, B: sonrasi
def tt(d): return np.arange(int(d*SR))/SR
def filt(x,k,f,o=2): return sg.sosfilt(sg.butter(o,f,k,fs=SR,output='sos'),x,axis=0)
bp=lambda x,a,b,o=2: filt(x,'band',[a,b],o); lp=lambda x,f,o=2: filt(x,'low',f,o); hp=lambda x,f,o=2: filt(x,'high',f,o)
noise=lambda d: rng.normal(size=int(d*SR))
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def st2(d): return np.stack([noise(d),noise(d)],1)
def add(bus,x,t,g=1.,pan=0.):
    i=int(round(t*SR)); m=min(len(x),n-i)
    if m<=0: return
    if x.ndim==1: a=(np.clip(pan,-1,1)+1)*np.pi/4; x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    bus[i:i+m]+=x[:m]*g
def fo(x,ms=8): m=min(len(x),int(ms*SR/1000)); x[-m:]*=np.linspace(1,0,m).reshape((-1,)+(1,)*(x.ndim-1)); return x
def hz(name):
    s={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[name[0]]; r=name[1:]; 
    if r[0]=='b': s-=1; r=r[1:]
    elif r[0]=='#': s+=1; r=r[1:]
    return 440*2**((s-9)/12+int(r)-4)
def warm(f,d,soft=.45):            # insan: kece piyano + yay
    t=tt(d); x=np.zeros_like(t); tau=np.clip(2.6*(220/f)**.45,.2,5)
    for k in range(1,int(min(13,9000/f))+1):
        fk=f*k*np.sqrt(1+.00035*k*k); a=k**(-1.25-soft)
        for det in (-.3,.35): x+=.5*a*np.sin(2*np.pi*(fk+det)*t+rng.uniform(0,6.3))*(.75*np.exp(-t*(1+.35*k)/tau)+.25*np.exp(-t*(1+.2*k)/tau/2))
    x*=np.clip(t/min(.014,d*.2),0,1)
    if d>1: v=sum(np.sin(2*np.pi*f*k*t+.9*np.sin(2*np.pi*4.6*t)*np.clip(t-.4,0,1)*.35*k+k)/k**1.7 for k in range(1,9)); x+=.22*v*np.clip(t/.7,0,1)**1.5*np.exp(-np.clip(t-.7,0,None)/(d*.22))
    return fo(x,min(60,d*250))
def glass(f,d):                    # makine: cam
    t=tt(d); x=np.zeros_like(t)
    for r,a,q in ((1,1,1.),(2.0,.30,.7),(2.756,.26,.45),(5.404,.12,.22),(8.93,.05,.12)):
        if f*r<16000: x+=a*np.sin(2*np.pi*f*r*t+.35*np.sin(2*np.pi*f*2*t)*np.exp(-t*5))*np.exp(-t/(d*.34*q))
    x+=.35*np.sin(2*np.pi*f*1.003*t)*np.clip(t/.25,0,1)*np.exp(-t/(d*.3)); return fo(x*np.clip(t/.004,0,1),min(40,d*250))
phi=lambda t: W0*TAU0/(1-PW)*(1-(np.maximum(TC-t,0)/TAU0)**(1-PW))+.35
P=W0*TAU0/(1-PW); tphase=lambda p: TC-TAU0*np.maximum(1-p/P,0)**(1/(1-PW))
# --- bosluk
bed=lp(st2(DUR),210)*(ss(0,3,T)*(1-ss(79.0,79.7,T)))[:,None]; A+=bed*.030*(T<TC)[:,None]; B+=bed*.020*(T>=TC+2.5)[:,None]*ss(TC+2.5,TC+6,T)[:,None]
def say(ev):
    for v,t,notes in ev:
        bus,bw=(A,Aw) if t<TC else (B,Bw)
        for i,(nm,dt,g) in enumerate(notes):
            f=hz(nm)
            if v in 'ab':
                w=warm(f,5.) if v=='a' else glass(f,4.5); p=-.28 if v=='a' else .28; k=.30 if v=='a' else .17; add(bus,w,t+dt,k*g,p); add(bw,w,t+dt,k*g*(.55 if v=='a' else 1.1),-p*.5)
            else:
                for w,k,p in ((warm(f,5.5),.26,-.12),(glass(f*2,5.),.085,.12)): add(bus,w,t+dt,k*g,p); add(bw,w,t+dt,k*g*.9,-p)
say([('a',4.3,[('A3',0,1),('D4',.62,.9)]),('b',10.95,[('D5',0,1),('A5',.18,.8)]),('a',14.7,[('F3',0,.9),('C4',.5,.9)]),('b',18.05,[('C5',0,.9),('A4',.42,.8),('D5',.95,1)]),
     ('a',22.75,[('D3',0,1),('Eb3',.9,.75)]),('b',26.25,[('A4',0,.9),('G4',.5,.8),('F4',1.25,.9),('D4',2.0,1)]),('a',31.55,[('D3',0,.9),('F3',.35,.8)]),('b',34.35,[('D4',0,.9),('F4',.35,.8)]),
     ('a',37.65,[('A3',0,.9),('C4',.4,.8),('E4',.8,.9)]),('b',39.05,[('F4',0,.9),('G4',.4,.8),('A4',.8,1)]),('a',42.2,[('D4',0,.9)]),('b',42.85,[('E4',0,1)]),('a',43.4,[('F4',0,.9)]),('b',43.85,[('A4',0,1)]),
     ('c',57.45,[('D4',0,.9),('A3',.02,.7)]),('c',69.7,[('A3',0,.95),('D4',.62,.85)])])
# --- halka: harmonik dizinin belirmesi
d=5.2; q=tt(d); sw=ss(0,2.5,q)*(1-ss(3.0,5.1,q)); x=np.zeros((len(q),2))
for i,h in enumerate((4,5,6,7,8,9,10,11,12,14,16,18)):
    e=ss(i*.13,1.5+i*.13,q); f=73.416*h; ph=rng.uniform(0,6); am=1+.35*np.sin(2*np.pi*(.7+.23*i)*q+i); s=np.sin(2*np.pi*f*q+ph)*e*am/h**.75; pn=np.sin(i*2.1); x[:,0]+=s*(1-pn*.7); x[:,1]+=s*(1+pn*.7)
add(A,x*sw[:,None],8.4,.095); add(Aw,x*sw[:,None],8.4,.16)
# --- iki ugultu, yorungeyle birlikte doner
p=phi(T); on=ss(1.6,4.5,T); two=ss(T2-.4,T2+3,T); live=(T<TC)
def drone(f,hs,mod=0): 
    s=0
    for h,a in hs: s=s+a*np.sin(2*np.pi*f*h*T+h*1.3+mod*np.sin(2*np.pi*f*2*T))
    return s
da=drone(36.708,((1,.8),(2,1),(3,.5),(4,.35),(6,.16),(8,.07)))+.6*np.sin(2*np.pi*73.8*T); db=drone(110.,((1,.55),(2,.6),(3.01,.25),(4,.22),(5.4,.07)),.6)
g=.5+.9*ss(TC-14,TC-.5,T)
for s,sg_,k,e in ((da,1,.075,on*(1+two*.1)),(db,-1,.055,two)):
    am=np.where(T<T2,1,.62+.38*sg_*np.sin(p)); pn=np.where(T<T2,0,sg_*np.cos(p)*.75)*two; ang=(pn+1)*np.pi/4; w=s*am*e*g*k*live; A[:,0]+=w*np.cos(ang)*1.3; A[:,1]+=w*np.sin(ang)*1.3
# --- tempo = yorunge
MA=['D3','A3','F3','C4','D3','A3','E3','C4']; MB=['F4','E4','C4','G4','A4','G4','E4','D4']
i=0; ph=0.
while True:
    late=ph>P*.30; step=np.pi/8 if late else np.pi/4; ph+=step
    if ph>=P*.985: break
    t=float(tphase(ph)); nx=float(tphase(min(ph+step,P))); dt=nx-t; ta=TC-t; odd=i%2; f=hz((MB if odd else MA)[(i//2)%8])*2**(0 if ta>9 else 1 if ta>.9 else 2); d=float(np.clip(dt*3.2,.05,3.8))
    lvl=(.42+.58*ss(30,3,ta))*(1 if ta>.3 else .8); pn=.7*np.cos(phi(t))*(1 if not odd else -1)
    if d>.05:
        w=glass(f,d) if odd else warm(f,d,.35); k=.105 if odd else .20; add(A,w,t,k*lvl,pn); add(Aw,w,t,k*lvl*(.8 if ta>3 else .35),-pn*.6)
        if ta<16: w=warm(f/4,min(d,1.6),.6); add(A,w,t,.15*lvl,-pn*.3)
    i+=1
# --- her yarim turda gecis ruzgari + davul
h0=int(np.ceil(phi(T2)/np.pi)); k=h0
while k*np.pi-.35<P*.985:
    t=float(tphase(k*np.pi-.35)); ta=TC-t; w=W0*(max(ta,1e-6)/TAU0)**-PW; L=float(np.clip(1.5/w,.03,2.6)); q=tt(2*L); e=np.exp(-((q-L)/(L*.40))**2); s=np.stack([bp(noise(2*L),min(140+60*w,2500),min(700+900*w,9000)),bp(noise(2*L),min(150+60*w,2600),min(800+900*w,9000))],1)*e[:,None]
    pa=np.linspace(-1,1,len(q))*(1 if k%2 else -1); s[:,0]*=(1-.8*pa)*.6; s[:,1]*=(1+.8*pa)*.6; add(A,fo(s),max(t-L,0),.055+.26*ss(16,1,ta))
    if ta<22 and ta>.004:
        D=float(np.clip(.9*np.pi/w,.02,1.1)); q=tt(D); x=np.tanh(2.*np.sin(2*np.pi*(44*q+2.6*(1-np.exp(-q/.028))))*np.exp(-q/(D*.30)))*.6; add(A,fo(x,3),t,.20+.40*ss(20,2,ta)); add(Aw,x,t,.10)
    k+=1
# --- kutlecekim dalgasi
ta=np.maximum(TC-T,1e-5); C=34*TAU0**.375; f=C*ta**-.375; pc=2*np.pi*C*(TAU0**.625-ta**.625)/.625; amp=(ta/TAU0)**-.25; amp=np.clip((amp-1)/6.5,0,1.25)*ss(T2,T2+8,T)*live
ch=(np.sin(pc)+.55*np.sin(2*pc+.4)*(f*2<9000)+.30*np.sin(3*pc)*(f*3<9000)+.16*np.sin(4*pc)*(f*4<9000))*amp; ch=np.tanh(ch*1.3)*.62; A+=np.stack([ch,np.roll(ch,int(.0006*SR))],1)*.52; Aw+=np.stack([ch,ch],1)*.05
d=2.6; q=tt(d); r=58+560*np.exp(-q/.085); x=np.sin(2*np.pi*np.cumsum(r)/SR)*np.exp(-q/.30); add(B,fo(x),TC,.62); add(Bw,x,TC,.62)
d=6.; q=tt(d); x=np.tanh(2.2*np.sin(2*np.pi*np.cumsum(33+44*np.exp(-q/.22))/SR)*np.exp(-q/1.5)*np.clip(q/.004,0,1))*.72+.18*np.sin(2*np.pi*110*q)*np.exp(-q/.9); add(B,fo(x),TC,.66); add(Bw,x,TC,.25)
d=4.6; q=tt(d); cut=ss(0,.05,q)*np.exp(-q/1.15); w=lp(st2(d),1900)*.7+bp(st2(d),300,900); add(B,fo(w*cut[:,None],400),TC,.20); add(Bw,w*cut[:,None],TC,.10)
# --- bir olmak: re majore acilis, ayni ezgi iki tiniyla
def pad(fs,d,cut,det=.006):
    q=tt(d); o=np.zeros((len(q),2))
    for f in fs:
        for i in range(4):
            ff=f*(1+det*(i-1.5)/2); ph=np.cumsum(ff*(1+.001*np.sin(2*np.pi*rng.uniform(.07,.25)*q+rng.uniform(0,6))))/SR; w=sum(np.sin(2*np.pi*h*ph+h)/h**1.25 for h in range(1,int(min(16,6000/ff))+1)); pn=i/1.5-1; o[:,0]+=w*(1-pn*.8); o[:,1]+=w*(1+pn*.8)
    return lp(o,cut)
d=14.5; q=tt(d); e=ss(0,5,q)*(1-ss(8.5,14.4,q)); x=pad([hz(k) for k in ('D2','A2','E3','F#3','A3')],d,1500)*e[:,None]; add(B,x,TC+2.6,.040); add(Bw,x,TC+2.6,.055)
for j,(nm,g_) in enumerate((('F#4',.8),('E4',.75),('A4',.85),('F#4',.7),('D4',.8),('E4',.65),('A3',.6))):
    t=58.9+j*1.22; ff=hz(nm); 
    for w,k_,p_ in ((warm(ff,5.),.22,-.2),(glass(ff*2,4.5),.075,.2)): add(B,w,t,k_*g_,p_); add(Bw,w,t,k_*g_*.9,-p_)
# --- cevap: bilinmeyen bir tini (7. ve 11. dogal harmonik)
d=4.4; q=tt(d); f=hz('D3'); x=np.zeros((len(q),2))
for i,(r,a) in enumerate(((4,.9),(7,.8),(11,.55),(13,.32),(17,.2),(22,.1))):
    s=a*np.sin(2*np.pi*f*r*q+1.4*np.sin(2*np.pi*f*.5*q)*np.exp(-q*1.2))*np.exp(-q/(1.5/(1+.12*i)))*(1+.3*np.sin(2*np.pi*(5+i)*q)); pn=.35+.4*np.sin(i*1.9); x[:,0]+=s*(1-pn); x[:,1]+=s*(1+pn)
x*=np.clip(q/.05,0,1)[:,None]; add(B,fo(x,300),77.7,.17); add(Bw,x,77.7,.20)
def verb(x,d,cut,pre=.025):
    q=tt(d); ir=np.stack([lp(noise(d),cut),lp(noise(d),cut)],1)*np.exp(-q*6.2/d)[:,None]; ir=hp(ir,130); ir/=np.sqrt((ir**2).sum(0)); o=np.zeros_like(x); p=int(pre*SR)
    for c in range(2): y=sg.fftconvolve(x[:,c],ir[:,c])[:n]; o[p:,c]=y[:n-p]
    return o
a=(A+.85*verb(Aw,4.2,5000)); b=B+.9*verb(Bw,6.5,4600); a=hp(a,24)*np.clip((TC-T)/.012,0,1)[:,None]; b=hp(b,24)
ka=np.interp(T,[0,4,10.5,14,30,37,44,49,51.3,52],[.55,.36,.42,.34,.40,.44,.50,.66,.95,1.12]); kb=np.interp(T,[52,52.8,55,58,68,77,78,82],[1.05,.80,.42,.36,.38,.38,.36,.36])
mix=(a*ka[:,None]+b*kb[:,None])*1.25*np.clip((DUR-.05-T)/.6,0,1)[:,None]; pk=np.abs(mix).max(1); print("tepe on",pk.max())
w=int(.005*SR); g=np.minimum(1,.88/np.maximum(maximum_filter1d(pk,2*w+1),1e-6)); g=uniform_filter1d(-maximum_filter1d(-g,2*w),2*w); mix=np.clip(mix*g[:,None],-.97,.97)
wavfile.write("out/ses.wav",SR,(mix*32767).astype(np.int16))
for s,e in ((0,4),(4,8.5),(8.5,13.6),(13.6,22),(22,30.6),(30.6,37),(37,46.4),(46.4,50),(50,52),(52,53),(53,56),(56,68),(68,77.6),(77.6,82)):
    r=mix[int(s*SR):int(e*SR)]; print(f"{s:5}-{e:5} rms {20*np.log10(np.sqrt((r**2).mean())+1e-9):6.1f}  tepe {20*np.log10(np.abs(r).max()+1e-9):6.1f}")
