/* Boğaz Ejderhası — çekirdek: ad alanı, yardımcılar, ortak gölgelendirici parçaları */
'use strict';
window.BGZ = window.BGZ || {};
(() => {
  const B = BGZ, T = THREE;
  B.clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  B.lerp = (a, b, t) => a + (b - a) * t;
  B.sat = x => x < 0 ? 0 : x > 1 ? 1 : x;
  B.ss = (a, b, x) => { x = B.sat((x - a) / (b - a)); return x * x * (3 - 2 * x); };
  B.damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
  B.rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  B.bytes = s => { const b = atob(s), n = b.length, a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = b.charCodeAt(i); return a; };
  B.ll = (lat, lon) => ({ x: (lon - B.map.lon0) * B.map.mx, z: -(lat - B.map.lat0) * B.map.my });
  B.loadImage = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

  /* Her malzemenin paylaştığı değerler: aynı nesneler, tek yerden güncellenir */
  B.U = {
    uTime: { value: 0 }, uSky: { value: null }, uSunDir: { value: new T.Vector3(.4, .5, .3) }, uSunCol: { value: new T.Vector3(1, 1, 1) },
    uFog: { value: new T.Vector4(1 / 26000, 1 / 1500, 0, 1 / 40) }, uNight: { value: 0 }, uAmb: { value: new T.Vector3(.3, .4, .6) }, uReflPass: { value: 0 }, uWind: { value: new T.Vector2(1, .2) }
  };
  B.GLSL_NOISE = `
  #ifndef BGZ_N
  #define BGZ_N
  #define sat(x) clamp(x,0.,1.)
  float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
  float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
  float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
  float fbm2(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.1;a*=.5;}return s;}
  #endif
`;
  B.GLSL_SKY = `
  uniform sampler2D uSky;uniform vec3 uSunDir,uSunCol;uniform vec4 uFog;uniform float uNight;
  vec2 skyUV(vec3 d){return vec2(atan(d.z,d.x)*.15915494+.5,.5+.5*sign(d.y)*sqrt(abs(d.y)));}
  vec3 skyL(vec3 d){return texture2D(uSky,skyUV(d)).rgb;}
  float fogTau(float y,float dy,float L,float dens,float k){float e=k*dy*L;float f=abs(e)>1e-3?(1.-exp(-e))/e:1.-.5*e;return dens*exp(-k*max(y,-20.))*f*L;}
  vec3 bgzFog(vec3 c,vec3 wp){vec3 v=wp-cameraPosition;float L=length(v);v/=max(L,1e-3);
    float t=fogTau(cameraPosition.y,v.y,L,uFog.x,uFog.y)+fogTau(cameraPosition.y,v.y,L,uFog.z,uFog.w);
    vec3 e=exp(-min(t,40.)*vec3(.82,1.,1.22));vec3 s=skyL(normalize(vec3(v.x,abs(v.y)*.35+.035,v.z)));
    float g=max(dot(v,uSunDir),0.);s*=1.+.35*g*g*g*g;return c*e+s*(1.-e);}`;
  B.shareU = sh => { for (const k in B.U) sh.uniforms[k] = B.U[k]; };

  /* three.js malzemesini yamalar: atmosferik perspektif + isteğe bağlı kod ekleri */
  B.patch = (mat, o = {}) => {
    mat.onBeforeCompile = sh => {
      B.shareU(sh); if (o.uniforms) Object.assign(sh.uniforms, o.uniforms);
      let v = sh.vertexShader, f = sh.fragmentShader;
      v = v.replace('#include <common>', `#include <common>\nvarying vec3 vWP;${o.vPars || ''}`);
      if (o.vBegin) v = v.replace('#include <begin_vertex>', `#include <begin_vertex>\n${o.vBegin}`);
      if (o.vNormal) v = v.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${o.vNormal}`);
      v = v.replace(/}\s*$/, `${o.vEnd || ''}\n{vec4 q=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nq=instanceMatrix*q;\n#endif\nvWP=(modelMatrix*q).xyz;}\n}`);
      f = f.replace('#include <common>', `#include <common>\nvarying vec3 vWP;${B.GLSL_SKY}${B.GLSL_NOISE}\nuniform float uTime,uReflPass;uniform vec3 uAmb;${o.fPars || ''}`);
      if (o.fColor) f = f.replace('#include <color_fragment>', `#include <color_fragment>\n${o.fColor}`);
      if (o.fRough) f = f.replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${o.fRough}`);
      if (o.fNormal) f = f.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${o.fNormal}`);
      if (o.fEmissive) f = f.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${o.fEmissive}`);
      f = f.replace('#include <lights_fragment_begin>', B.LIGHTS).replace('#include <opaque_fragment>', `${o.fOut || ''}\n#include <opaque_fragment>`);
      f = f.replace('#include <fog_fragment>', 'gl_FragColor.rgb=bgzFog(gl_FragColor.rgb,vWP);');
      f = f.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif(uReflPass>.5&&vWP.y<-.05)discard;');
      sh.vertexShader = v; sh.fragmentShader = f;
    };
    mat.customProgramCacheKey = () => o.key || 'bgz-base';
    mat.fog = false; return mat;
  };

  /* İki kademeli gölge: ışık 0 = yakın harita (ejderha), ışık 1 = geniş harita. Aydınlatma tek kez hesaplanır. */
  B.LIGHTS = T.ShaderChunk.lights_fragment_begin.replace(/#if \( NUM_DIR_LIGHTS > 0 \) && defined\( RE_Direct \)[\s\S]*?#pragma unroll_loop_end\s*#endif/, `
  #if ( NUM_DIR_LIGHTS > 1 ) && defined( RE_Direct )
  { DirectionalLight dl=directionalLights[0]; getDirectionalLightInfo(dl,directLight); float sh=1.;
    #if defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 1 )
    { vec3 a=vDirectionalShadowCoord[0].xyz/vDirectionalShadowCoord[0].w, b=vDirectionalShadowCoord[1].xyz/vDirectionalShadowCoord[1].w;
      vec2 da=abs(a.xy-.5),db=abs(b.xy-.5); float ia=smoothstep(.5,.44,max(da.x,da.y))*step(a.z,1.)*step(0.,a.z), ib=smoothstep(.5,.42,max(db.x,db.y))*step(b.z,1.);
      float s0=ia>0.?getShadow(directionalShadowMap[0],directionalLightShadows[0].shadowMapSize,directionalLightShadows[0].shadowBias,directionalLightShadows[0].shadowRadius,vDirectionalShadowCoord[0]):1.;
      float s1=ib>0.?getShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,directionalLightShadows[1].shadowBias,directionalLightShadows[1].shadowRadius,vDirectionalShadowCoord[1]):1.;
      sh=min(mix(1.,s0,ia),mix(1.,s1,ib)); }
    #endif
    directLight.color*=sh; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight); }
  #endif`);
})();
