"""libkerr.so sarmalayıcısı (ctypes)"""
import ctypes as C, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fizik as F
f, i = C.c_float, C.c_int
class Params(C.Structure):
    _fields_ = [('a',f),('rplus',f),('camA',f*3),('camB',f*3),('tetA',f*16),('tetB',f*16),('tA',f),('tB',f),('tanx',f),('tany',f),
        ('shx',f),('shy',f),('W',i),('H',i),('pano',i),('pixang',f),('rin',f),('rout',f),('h0',f),('kappa',f),('Tin',f),('tslope',f),('gain',f),
        ('beta',f),('contrast',f),('stream',f),('jet',f),('warp',f),('warpr',f),('arms',f),('tvar',f),('ipow',f),('wb',f),('flash',f),('flashw',f),('flashd',f*3),('eps',f),('maxsteps',i),('resc',f),('nvel',i),('vel_r0',f),('vel_dr',f),
        ('nbb',i),('bb_l0',f),('bb_dl',f),('skyW',i),('skyH',i),('skyL',i),('skygain',f),('ince',f)]
VARSAYILAN = dict(a=0.9, rin=3.7, rout=24.0, h0=0.022, kappa=3.0, Tin=11500., tslope=0.92, gain=0.8, beta=3.0, contrast=3.2, stream=0.30,
                  jet=0.30, warp=0.26, warpr=7.0, arms=0.9, tvar=0.95, ipow=2.9, wb=1.0, flash=0.0, flashw=0.3, flashd=(0.,0.,1.), eps=0.075, maxsteps=420, resc=900.0, skygain=0.06, ince=0.)   # ince=0: kamera yarıçapından otomatik
class Motor:
    def __init__(self, lib=None, gok=None):
        lib = lib or os.environ.get('KERR_LIB') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libkerr.so')
        self.L = C.CDLL(lib); assert self.L.kerr_params_size() == C.sizeof(Params), 'yapı uyuşmazlığı'
        self.bb, self.bl0, self.bdl = F.bb_tablosu(); self._vel = {}
        self.mips = None; self.stars = None
        if gok: self.gok_yukle(gok)
    def gok_yukle(self, yol):
        d = np.load(yol); m = d['gok'].astype(np.float32); self.miplist = [m]
        while m.shape[0] > 4:
            m = 0.25*(m[0::2,0::2]+m[1::2,0::2]+m[0::2,1::2]+m[1::2,1::2]); self.miplist.append(np.ascontiguousarray(m))
        self.mips = (C.POINTER(f)*len(self.miplist))(*[x.ctypes.data_as(C.POINTER(f)) for x in self.miplist])
        s = d['yildiz'].astype(np.float32); self.NZ, self.NL = 1024, 2048
        zi = np.clip(((s[:,2]*0.5+0.5)*self.NZ).astype(int), 0, self.NZ-1)
        li = np.clip(((np.arctan2(s[:,1], s[:,0])/(2*np.pi)+0.5)*self.NL).astype(int), 0, self.NL-1)
        k = zi*self.NL+li; o = np.argsort(k, kind='stable'); self.stars = np.ascontiguousarray(s[o])
        self.cell = np.concatenate([[0], np.cumsum(np.bincount(k, minlength=self.NZ*self.NL))]).astype(np.int32)
    def ciz(self, W, H, camA, camB, tanx, tany, shx=0, shy=0, pano=False, aa=4, aathr=0.018, seed=0, stargain=0.3, magcap=40., aux=False, disk=None):
        """camA/camB: (konum, tetrad, t) perde açılış ve kapanış"""
        d = dict(VARSAYILAN); d.update(disk or {}); P = Params()
        for k, v in d.items(): setattr(P, k, (f*3)(*v) if k == 'flashd' else v)
        a = float(np.float32(d['a'])); P.rplus = F.ufuklar(a)[0]
        for n, c in (('A', camA), ('B', camB)):
            setattr(P, 'cam'+n, (f*3)(*c[0])); setattr(P, 'tet'+n, (f*16)(*np.asarray(c[1]).ravel())); setattr(P, 't'+n, c[2])
        if not d['ince']: q = min(max((10.9-F.ks(a, np.asarray(camA[0], float))[0])/3.9, 0), 1); P.ince = 1+3*q*q*(3-2*q)
        P.tanx, P.tany, P.shx, P.shy, P.W, P.H, P.pano = tanx, tany, shx, shy, W, H, int(pano)
        P.pixang = (np.pi/H) if pano else 2*tanx/W
        if a not in self._vel: self._vel[a] = F.hiz_tablosu(a)
        vel, P.vel_r0, P.vel_dr = self._vel[a]; P.nvel = len(vel)
        P.nbb, P.bb_l0, P.bb_dl = len(self.bb), self.bl0, self.bdl
        P.skyW, P.skyH, P.skyL = self.miplist[0].shape[1], self.miplist[0].shape[0], len(self.miplist)
        out = np.zeros((H, W, 4), np.float32); ax = np.zeros((H, W, 4), np.float32) if aux else None; st = (i*3)()
        p = lambda x, t=f: x.ctypes.data_as(C.POINTER(t))
        self.L.kerr_frame(C.byref(P), p(vel), p(self.bb), self.mips, p(self.stars) if stargain > 0 else None, p(self.cell, i), self.NZ, self.NL,
                          f(stargain), f(magcap), int(aa), f(aathr), int(seed), p(out), p(ax) if aux else None, st)
        self.stat = list(st); return (out, ax) if aux else out
def gozlemci(a, X, bak, yukari=(0,0,1), v=None, u=None, roll=0.0, t=0.0):
    """Basit bakış: konum X, hedef yönü bak"""
    X = np.array(X, float); ileri = np.array(bak, float)-X; ileri /= np.linalg.norm(ileri); sag = np.cross(ileri, yukari); sag /= np.linalg.norm(sag); yuk = np.cross(sag, ileri)
    c, s = np.cos(roll), np.sin(roll); sag, yuk = c*sag+s*yuk, c*yuk-s*sag
    if u is None: u = F.dort_hiz(a, X, v if v is not None else (0,0,0))
    return (X, F.tetrad(a, X, u, sag, yuk, ileri), t)
