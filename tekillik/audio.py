"""Filmin sesi: her sahne bir oncekinin 2/3 suresinde ve tam besli yukarida ayni ezgi."""
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile
SR=48000; DUR=100.0; TP,TS=8.0,44.0; n=int(DUR*SR); rng=np.random.default_rng(5)
t0=lambda k: TS-36*(2/3)**k; Tk=lambda k: 12*(2/3)**k
A=np.zeros((n,2)); Aw=np.zeros((n,2)); B=np.zeros((n,2)); Bw=np.zeros((n,2))   # A: t*'a kadar, B: sonrasi (w: yankiya giden)
def add(bus,x,t,g=1.,pan=0.):
    i=int(round(t*SR)); 
    if i<0: x=x[-i:]; i=0
    m=min(len(x),n-i)
    if m<=0: return
    if x.ndim==1: a=(pan+1)*np.pi/4; x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
    bus[i:i+m]+=x[:m]*g
def tt(d): return np.arange(int(d*SR))/SR
def bp(x,lo,hi,o=2): return sg.sosfilt(sg.butter(o,[lo,min(hi,SR*.49)],'band',fs=SR,output='sos'),x,axis=0)
def lp(x,f,o=2): return sg.sosfilt(sg.butter(o,min(f,SR*.49),'low',fs=SR,output='sos'),x,axis=0)
def hp(x,f,o=2): return sg.sosfilt(sg.butter(o,f,'high',fs=SR,output='sos'),x,axis=0)
def noise(d): return rng.normal(size=int(d*SR))
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def fadeout(x,ms=6):
    m=min(len(x),int(ms*SR/1000)); x[-m:]*=np.linspace(1,0,m).reshape((-1,)+(1,)*(x.ndim-1)); return x

def piano(f,d,bright=1.,soft=0.):
    d=max(d,.03); t=tt(d); x=np.zeros_like(t); K=int(min(14,.45*SR/f))
    tau=np.clip(2.6*(220/f)**.45,.12,5)
    for k in range(1,max(2,K+1)):
        fk=f*k*np.sqrt(1+.00035*k*k); a=k**(-1.25-soft)*np.exp(-.10*k/bright)*(1-.5*(k%7==0))
        for det in (-.35,.4): x+=a*.5*np.sin(2*np.pi*(fk+det*.6)*t+rng.uniform(0,6.3))*(.75*np.exp(-t/(tau/(1+.35*k)))+.25*np.exp(-t/(tau*2/(1+.2*k))))
    at=min(.006+.02*soft,d*.2); x*=np.clip(t/at,0,1)
    if d>.1: h=bp(noise(.05),300,2600)*np.exp(-tt(.05)*110); x[:len(h)]+=h*.10*(1-soft)
    return fadeout(x,min(40,d*300))

M=np.array([1,3/2,9/4,12/5,9/4,3/2,9/5,3/2]); ROOT=110.
# --- kendine benzeyen ezgi
for k in range(0,17):
    T=Tk(k); s=t0(k); r=ROOT*1.5**k; dn=T/8
    g=.30*(1.0 if k<3 else 1.0*.90**(k-3)); 
    for j,m in enumerate(M):
        f=r*m; t=s+j*dn
        if k==0 and j==0: t+=.0
        for o,go in ((1,1.),(.5,.75 if k>=2 else 0),(.25,.7 if k>=4 else 0),(.125,.6 if k>=6 else 0),(1/16,.55 if k>=8 else 0)):
            ff=f*o
            if go==0 or ff>9000 or ff<50: continue
            x=piano(ff,min(5.5,max(dn*3.2,.05)),bright=1+.18*k); lo=(300/ff)**.25 if ff>300 else 1
            p=.55*np.sin(j*2.4+k); add(A,x,t,g*go*lo,p); add(Aw,x,t,g*go*lo*(.55 if k<5 else .3),-p*.6)
# --- vurus: ritimden perdeye
for k in range(1,22):
    T=Tk(k); s=t0(k)
    sub=8 if k>=2 else 2
    for j in range(sub):
        t=s+j*T/sub; d=min(.5,max(T/sub*1.6,.012)); q=tt(d); f0=46*1.5**(k*.42); a=(1.0 if j==0 else .42 if j%4==0 else .20)*(.55 if k==1 else 1)
        if t>=TS-1e-4: continue
        x=np.sin(2*np.pi*(f0*q+f0*1.6*.03*(1-np.exp(-q/.03))))*np.exp(-q/(d*.33))*np.clip(q/.001,0,1); x=np.tanh(x*2.2)*.6
        c=bp(noise(min(d,.03)),1500,7000)*np.exp(-tt(min(d,.03))*260); x[:len(c)]+=c*.25
        g=.55*min(1,.45+.09*k)*(.93**max(0,k-8)); add(A,fadeout(x,3),t,a*g,.25*(-1)**j*(j>0)); add(Aw,x,t,a*g*.18)
# --- sahne darbesi + emilme
for k in range(1,12):
    s=t0(k); T=Tk(k); d=min(3.2,T*1.2+.15); q=tt(d); f=(92*np.exp(-q/.16)+34); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q/(d*.30)); x=np.tanh(x*1.9)*.75
    nz=lp(noise(d),900+500*k)*np.exp(-q/(.09+.05*d)); y=x+nz*.35; g=.62*min(1,.50+.09*k)*(.94**max(0,k-6)); add(A,fadeout(y),s,g); add(Aw,fadeout(y.copy()),s,g*.5)
    Tp=Tk(k-1)*(.22 if k==1 else .34); q=tt(Tp); w=noise(Tp); st=np.stack([w,noise(Tp)],1); e=(q/Tp)**3.2
    st=sg.sosfilt(sg.butter(2,[260*1.18**k,min(3200*1.25**k,20000)],'band',fs=SR,output='sos'),st,axis=0)*e[:,None]; add(A,fadeout(st,5),s-Tp,.30*min(1,.4+.1*k)); add(Aw,st,s-Tp,.12)
# --- sonsuz yukselen ton (Shepard): f ~ 36/tau
t=np.arange(int(TP*SR),int(TS*SR))/SR; tau=np.maximum(TS-t,2e-5); ph0=2*np.pi*36*np.log(36/tau); lg=np.log2(36/tau); sh=np.zeros((len(t),2))
for o in range(-1,10):
    base=27.5*2.**o; 
    # katlanan oktav: her ses f=base*36/tau, pencere log-frekansta can egrisi
    for i in range(-14,1):
        fr=base*2.**i*36/tau
        if o!=0: break
        w=np.exp(-.5*((np.log2(np.maximum(fr,1e-3)/420))/1.35)**2)*(fr<15000)
        sh[:,0]+=w*np.sin(base*2.**i*ph0); sh[:,1]+=w*np.sin(base*2.**i*ph0*1.0025+1)
    for i in range(1,6):
        if o!=0: break
        fr=base*2.**i*36/tau; w=np.exp(-.5*((np.log2(np.maximum(fr,1e-3)/420))/1.35)**2)*(fr<15000)
        sh[:,0]+=w*np.sin(base*2.**i*ph0); sh[:,1]+=w*np.sin(base*2.**i*ph0*1.0025+1)
env=(np.clip((lg-.5)/6.0,0,1)**1.7); A[int(TP*SR):int(TS*SR)]+=sh*env[:,None]*.13
# --- dokular
def crackle(d,rate):
    x=np.zeros(int(d*SR)); m=rng.poisson(rate*d)
    for i in rng.integers(0,max(1,len(x)-900),m): 
        L=rng.integers(40,700); a=rng.pareto(2.2)*.12; x[i:i+L]+=min(a,1.1)*rng.normal(size=L)*np.exp(-np.arange(L)/(L*.22))
    lowr=lp(rng.normal(size=len(x)),170)*3.2*(.6+.4*np.interp(np.arange(len(x)),np.arange(len(x)//4800+2)*4800,rng.uniform(0,1,len(x)//4800+2)))
    return bp(x,500,9000)*1.3+lowr*.35
d=12.8; q=tt(d); fire=np.stack([crackle(d,15),crackle(d,15)],1)*(ss(0,1.6,q)*(1-ss(11.4,12.8,q)))[:,None]; add(A,fire,TP-.05,.42)
ck=np.sin(2*np.pi*4350*q)*(np.sin(2*np.pi*31*q)>.1)*(np.sin(2*np.pi*.83*q)>.25); add(A,lp(ck,6000)*ss(1,4,q)*(1-ss(10,12.5,q)),TP,.010,.7)
d=9.; q=tt(d); w=np.stack([bp(noise(d),220,900),bp(noise(d),240,1000)],1); mod=.45+.55*np.sin(2*np.pi*.16*q+.5)**2; add(A,w*(mod*ss(0,2.2,q)*(1-ss(7.2,9,q)))[:,None],t0(1),.33)
gr=np.stack([hp(noise(d),4500),hp(noise(d),4300)],1)*(mod**2*ss(1.5,4,q)*(1-ss(7.2,9,q)))[:,None]; add(A,gr,t0(1),.028)
s,T=t0(2),Tk(2); tm=s+.5
while tm<s+T-.3:
    dd=rng.uniform(.05,.13); x=bp(noise(dd),1400,5200)*np.hanning(int(dd*SR)); add(A,x,tm,.30*rng.uniform(.5,1),rng.uniform(-.5,.5)); add(Aw,x,tm,.12); tm+=dd+rng.uniform(.05,.16)*(1-.4*(tm-s)/T)
s,T=t0(3),Tk(3)
for j in range(22):
    u=1-(1-j/22)**1.35; x=bp(noise(.09),180,1500)*np.exp(-tt(.09)*55)+.5*bp(noise(.09),2500,8000)*np.exp(-tt(.09)*90)+.5*np.sin(2*np.pi*78*tt(.09))*np.exp(-tt(.09)*40); add(A,x,s+u*T,.50*(1 if j%2==0 else .55),.35*(-1)**j); add(Aw,x,s+u*T,.10)
s,T=t0(4),Tk(4); q=tt(T+.5); h=sum(np.sin(2*np.pi*50*k*q+k)*a for k,a in ((1,.5),(2,1),(3,.35),(4,.5),(6,.35),(8,.22),(12,.14),(18,.08))); add(A,np.tanh(h*.9)*ss(0,.12,q)*(1-ss(T-.1,T+.5,q)),s,.16)
for j in range(6): x=bp(noise(.05),700,4500)*np.exp(-tt(.05)*120); add(A,x,s+.03+j*.09,.5*.85**j,-.6+.24*j)
s,T=t0(5),Tk(5); pent=np.array([1,9/8,5/4,3/2,5/3,2,9/4,3])*440
for j in range(44):
    q=tt(.034); x=np.sign(np.sin(2*np.pi*rng.choice(pent)*rng.choice([1,2,3])*q))*np.exp(-q*50); add(A,lp(x,6000),s+j*T/44,.085,rng.uniform(-.8,.8)); c=hp(noise(.006),2500); add(A,c,s+j*T/44+.01,.10,rng.uniform(-.8,.8))
s,T=t0(6),Tk(6)
for j in range(36):
    q=tt(.05); f=rng.uniform(700,3400); x=np.sin(2*np.pi*f*q+3*np.sin(2*np.pi*rng.uniform(60,900)*q))*np.hanning(len(q)); add(A,x,s+rng.uniform(0,1)*T,.10,rng.uniform(-.9,.9))
# butun film, son 1.8 saniyede bir kez daha
src=A[int(TP*SR):int(41.5*SR)].mean(1); L=int(1.8*SR); e=np.linspace(0,1,L); idx=(1-(1-e)**1.6)*(len(src)-2); i=idx.astype(int)
cs=np.concatenate([[0],np.cumsum(src)]); w=int(len(src)/L/2)+1; mm=(cs[np.clip(i+w,0,len(src))]-cs[np.clip(i-w,0,len(src))])/(2*w); add(A,hp(mm,200)*(e**1.2),TS-1.8,1.6)
d=3.4; q=tt(d); nz=np.stack([hp(noise(d),1200),hp(noise(d),1200)],1)*((q/d)**5)[:,None]; add(A,nz,TS-d,.17)
sb=np.sin(2*np.pi*np.cumsum(40+70*(q/d)**4)/SR)*(q/d)**2.5; add(A,np.tanh(sb*2)*.5,TS-d,.45)

# --- tuslar
def key(heavy=0):
    d=.11; q=tt(d); x=bp(noise(d),1900*rng.uniform(.85,1.2),6500)*np.exp(-q*330)*.9+np.sin(2*np.pi*rng.uniform(170,240)*(1-.25*heavy)*q)*np.exp(-q*(75-30*heavy))*(.35+.4*heavy)+bp(noise(d),350,1100)*np.exp(-q*130)*(.7+.4*heavy)
    r=bp(noise(.03),2600,7500)*np.exp(-tt(.03)*330)*.28; i=int(rng.uniform(.058,.075)*SR); x[i:i+len(r)]+=r[:len(x)-i]; return fadeout(x)
def keys(fn): return [(float(l.split("\t")[0]),l.rstrip("\n").split("\t")[1]) for l in open(fn,encoding="utf8")]
K1,K2=keys("assets/keys1.txt"),keys("assets/keys2.txt")
for tm,s in K1: x=key(.5 if s.endswith(" ") else 0); add(A,x,tm,.34*rng.uniform(.75,1.1),rng.uniform(-.25,.25)); add(Aw,x,tm,.03)
x=key(1); add(A,x,6.5,.62); add(Aw,x,6.5,.10)
for tm,s in K2: x=key(.5 if s.endswith(" ") else 0); add(B,x,tm,.26*rng.uniform(.75,1.05),rng.uniform(-.25,.25)); add(Bw,x,tm,.045)
d=8.4; q=tt(d); room=lp(noise(d),240)*.9+.10*np.sin(2*np.pi*100*q)+.05*np.sin(2*np.pi*200*q); add(A,room*ss(0,.8,q)*(1-ss(6.4,8.2,q)),0,.045)
d=1.6; q=tt(d); x=(np.sin(2*np.pi*np.cumsum(220+330*(q/d)**2)/SR)+.5*np.sin(2*np.pi*np.cumsum(330+495*(q/d)**2)/SR))*np.sin(np.pi*q/d)**2; add(A,x,6.55,.05); add(Aw,x,6.55,.10)
d=.9; q=tt(d); add(A,bp(noise(d),180,1600)*np.clip(q/.05,0,1)*np.exp(-q*5.5),7.92,.55)

# --- olay ufku
def saws(fs,d,cut0,cut1,det=.006,v=4):
    q=tt(d); out=np.zeros((len(q),2))
    for f in fs:
        for i in range(v):
            ff=f*(1+det*(i-(v-1)/2)/v*2); p=np.cumsum(ff*(1+.0012*np.sin(2*np.pi*rng.uniform(.08,.3)*q+rng.uniform(0,6))))/SR+rng.uniform(); w=sum(np.sin(2*np.pi*h*p)/h for h in range(1,int(min(26,9000/ff)))); pn=(i/(v-1)*1.6-.8); out[:,0]+=w*(1-pn)*.5; out[:,1]+=w*(1+pn)*.5
    c=np.geomspace(cut0,cut1,24); seg=np.linspace(0,len(q),25).astype(int); res=np.zeros_like(out)
    Fs=[lp(out,x) for x in np.geomspace(min(cut0,cut1),max(cut0,cut1),6)]; pos=np.interp(np.linspace(0,1,len(q)),[0,1],[0,5] if cut1>cut0 else [5,0]); a=np.clip(pos.astype(int),0,4); fr=(pos-a)[:,None]
    st=np.stack(Fs); ii=np.arange(len(q)); return st[a,ii]*(1-fr)+st[a+1,ii]*fr
d=15.; q=tt(d); e=ss(0,4.5,q)*(1-ss(11.2,14.6,q)); dr=saws([36.71,55.,73.42],d,110,900)*e[:,None]*(1+.22*np.sin(2*np.pi*.21*q))[:,None]; add(B,np.tanh(dr*.5)*1.1,TS+1.15,.34)
sbb=np.sin(2*np.pi*36.71*q)+.6*np.sin(2*np.pi*73.42*q); add(B,np.tanh(sbb*1.3)*e,TS+1.15,.24)
ch=saws([146.83,220.,329.63,349.23],d,300,2600,.010,5)
vow=bp(ch,560,820,1)*1.2+bp(ch,980,1350,1)*.8+bp(ch,2400,3000,1)*.35; ec=ss(2.6,9.8,q)*(1-ss(11.4,14.4,q)); add(B,vow*ec[:,None],TS+1.15,.105); add(Bw,vow*ec[:,None],TS+1.15,.16)
d=4.; q=tt(d); x=np.sin(2*np.pi*np.cumsum(30+58*np.exp(-q/.35))/SR)*np.exp(-q/1.2)*np.clip(q/.02,0,1); add(B,np.tanh(x*2)*.7,TS+1.15,.5); add(Bw,x,TS+1.15,.3)
# --- goz
d=28.5; q=tt(d); air=np.stack([bp(noise(d),180,900,1),bp(noise(d),200,1000,1)],1)*(.5+.5*np.sin(2*np.pi*.115*q-1.3)**2)[:,None]*(ss(0,2.5,q)*(1-ss(25.6,28.4,q)))[:,None]; add(B,air,57.2,.032)
def pn(f,tm,g,p=0,d=6.5,soft=.5): x=piano(f,d,.8,soft); add(B,x,tm,g,p); add(Bw,x,tm,g*.75,-p)
pn(329.63,61.95,.30); pn(164.81,61.97,.18)
j=0
for tm in np.linspace(0,1,190)**.8*.85: f=440*M[j%8]*2**(rng.integers(0,3)); add(Bw,piano(f,.05,1),65.05+tm,.05*np.sin(np.pi*tm/.86)**1.2,np.sin(j*.7)); add(B,piano(f,.05,1),65.05+tm,.022*np.sin(np.pi*tm/.86),np.sin(j*.7)); j+=1
pn(220,66.0,.20,.1); pn(261.63,66.02,.16,-.1)
# "senin icin yavasladim": ezgi, ilk hizinda geri gelir
S0=70.1
for j,m in enumerate(M[:-1]):
    f=220*m; pn(f,S0+j*1.5,.40 if j else .44,.3*np.sin(j*2.4)); 
    if j in (0,2,4,6): pn({0:110,2:130.81,4:87.31,6:98}[j],S0+j*1.5+.01,.26,0,7)
d=15.; q=tt(d); st=saws([220,261.63,329.63],d,350,1100,.008,4)*(ss(0,5,q)*(1-ss(10.5,15,q)))[:,None]; add(B,st,S0,.018); add(Bw,st,S0,.032)
d=5.4; q=tt(d); f2=np.stack([crackle(d,13),crackle(d,13)],1)*(ss(0,1.3,q)*(1-ss(4.2,5.4,q)))[:,None]; add(B,f2,74.4,.15)
d=3.4; q=tt(d); z=saws([55,82.4,110],d,160,1400)*((q/d)**2.2*(1-ss(2.75,3.3,q)))[:,None]; add(B,z,82.9,.12); add(Bw,z,82.9,.05)
# --- son: imlec = kalp
z0=K2[-1][0]+.3
for b in range(5):
    tm=z0+b*1.06
    if tm>98.4: break
    for dt,g,f in ((0,1.,58),(.29,.68,68)):
        q=tt(.30); x=np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-q/.018)))/SR)*np.exp(-q/.070)*np.clip(q/.004,0,1); x=np.tanh(x*2.4)*.7+lp(noise(.30),300)*np.exp(-q*40)*.35; add(B,x,tm+dt,.62*g); add(Bw,x,tm+dt,.05*g)
pn(220,z0+1.06,.26,-.1,5,.7); pn(329.63,z0+1.08,.18,.1,5,.7); pn(277.18,z0+2.12,.20,.05,5,.7)

# --- yanki, birlestirme
def verb(x,d,cut,pre=.02):
    q=tt(d); ir=np.stack([lp(noise(d),cut),lp(noise(d),cut)],1)*np.exp(-q*6.2/d)[:,None]; ir=hp(ir,120); ir/=np.sqrt((ir**2).sum(0)); o=np.zeros_like(x)
    for c in range(2): y=sg.fftconvolve(x[:,c],ir[:,c])[:n]; p=int(pre*SR); o[p:,c]=y[:n-p]
    return o
a=A+.80*verb(Aw,3.4,5200); b=B+.85*verb(Bw,5.2,4200)
T=np.arange(n)/SR
kv=np.interp(T,[0,8,20,28,33.3,36.9,40,42,43.2,44],[1.0,.62,.60,.60,.60,.66,.76,.90,1.05,1.20]); a=hp(a*kv[:,None],24)
kb=np.interp(T,[44,45,55,60,61.6,70,83,87,100],[.27,.29,.31,.31,.52,.42,.42,.62,.62]); b=hp(b*kb[:,None],24)
cut=np.clip((TS-T)/.004,0,1); a*=cut[:,None]                       # t*: her sey bir anda susar
end=np.clip((98.62-T)/.05,0,1)
mix=(a+b)*end[:,None]
print("tepe on",np.abs(mix).max())
mix*=1.15; pk=np.abs(mix).max(1); 
# yumusak sinirlayici (5 ms ileri bakis)
w=int(.005*SR)
from scipy.ndimage import maximum_filter1d, uniform_filter1d
g=np.minimum(1,.86/np.maximum(maximum_filter1d(pk,2*w+1),1e-6)); g=uniform_filter1d(maximum_filter1d(-g,2*w)*-1,2*w); mix*=g[:,None]; mix*=cut[:,None]+(T>=TS)[:,None]*1.; mix=np.clip(mix,-.97,.97)
wavfile.write("out/ses.wav",SR,(mix*32767).astype(np.int16))
for s,e in ((0,8),(8,20),(20,28),(28,33.3),(33.3,37),(37,41),(41,44),(44,45.1),(46,57),(57,70),(70,83),(87,98)):
    r=mix[int(s*SR):int(e*SR)]; print(f"{s:5}-{e:5} rms {20*np.log10(np.sqrt((r**2).mean())+1e-9):6.1f} dB  tepe {20*np.log10(np.abs(r).max()+1e-9):6.1f}")
