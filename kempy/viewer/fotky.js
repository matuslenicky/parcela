/* Rezervácia v 3D z hotových záberov (kempy/foto: pohlady.py určí kamery, zabery.py ich vyrenderuje v Blenderi, publikuj.py ich pripraví pre web).
   Prehľad kempu aj každé miesto majú 8 záberov dookola a jeden zhora (prehľad navyše podrobné diely pre priblíženie). Ku každému záberu patrí mapa výšok
   (výška bodu nad trávnikom), z ktorej sa pre každý pixel dá spočítať, kde v priestore leží. Kamera prehliadky preto stojí vždy presne tam, kde stála
   kamera záberu: posun a priblíženie len vyberajú časť obrazu (setViewOffset), takže živé vrstvy (farebné plochy parciel, čísla, veci hosťa v izbe
   parcely) sedia na obraze na pixel. Obraz zapisuje aj hĺbku, takže živú vec za živým plotom alebo pod korunou zakryje to, čo je pred ňou.
   Medzi zábermi (otočenie okolo parcely, prelet z prehľadu k parcele) sa kreslia oba zábery ako reliéf (mriežka posunutá podľa mapy výšok)
   z pohybujúcej sa kamery a prelínajú sa; pod nimi leží reliéf prehľadu, aby na okrajoch nebolo prázdne miesto.
   Súradnice: metre, x východ, y hore, z juh (ako main.js). Zábery sú štvorcové; u ide zľava, v zdola (textúry s flipY). */
import * as THREE from 'three';

const SCRIPT = typeof document !== 'undefined' && document.currentScript && document.currentScript.src;
const UP = new THREE.Vector3(0, 1, 0);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const smooth = (a, b, t) => { const x = clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const D2R = Math.PI / 180;
const wrap = (a) => ((a % 360) + 540) % 360 - 180;           // uhol do [-180, 180)
const fwd = (a) => ((a % 360) + 360) % 360;                  // uhol do [0, 360)

function capture(eye, target, tan) {   // kamera záberu: poloha, smer, os doprava a nahor, otočenie pre three.js
  const E = new THREE.Vector3().fromArray(eye), T = new THREE.Vector3().fromArray(target);
  const f = T.clone().sub(E).normalize(), r = new THREE.Vector3().crossVectors(f, UP).normalize(), u = new THREE.Vector3().crossVectors(r, f);
  const Q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(r, u, f.clone().negate()));
  return { E, T, f, r, u, Q, tan };
}
function uvOf(c, p) {                  // bod v priestore -> [u, v, hĺbka] v zábere
  const dx = p.x - c.E.x, dy = p.y - c.E.y, dz = p.z - c.E.z, z = dx * c.f.x + dy * c.f.y + dz * c.f.z;
  return [((dx * c.r.x + dy * c.r.y + dz * c.r.z) / z / c.tan + 1) / 2, ((dx * c.u.x + dy * c.u.y + dz * c.u.z) / z / c.tan + 1) / 2, z];
}

/* ---------------- nastavenie času: záber má v sebe tieň jedného slnka. Z máp tieňov na zemi (kempy/foto/tiene.py, pôdorys celého kempu) sa pre každý
   bod zeme spočíta, koľko svetla mal na zábere (S = podiel oblohy, zvyšok slnko × tieň záberu) a koľko má vo zvolenej hodine; farba sa vynásobí pomerom.
   Počíta sa v x = farba^1,32 (späť z tónovej krivky AgX). Koľko svetla ostáva v tieni, je zmerané zvlášť pre trávu, piesok a cestu; povrch aj skutočná sila tieňa
   sa berú z rozmazaného záberu (lo, okolie ~0,4 m), lebo za vysokým stromom je tieň tmavší, než povie mapa oblohy, a na parcele „celej na slnku“ ostával vidno.
   V páse pri hrane tieňa rozhoduje jas záberu, nie mapa (inak by na hranách listov ostali žiarivé okraje), a výsledok nesmie byť jasnejší než zem na slnku.
   Voda, stromy, steny a strechy dostanú len celkový tón, kríky na brehu (výška 0, zelenšie než tráva v tieni) tiež.
   Mapa je v rovine 16 cm nad trávnikom, preto sa bod posunie k slnku (uOff = vodorovný posun na meter výšky). */
const SUN_GL = `
uniform sampler2D uS0, uSky, uSA, uSB, uCol, uHgt;
uniform vec3 uE, uR, uU, uF;
uniform float uTan, uVmax;
uniform float uSun, uSMix;
uniform vec2 uWat;
uniform vec3 uSC, uSkyT, uSunT, uAll;
uniform vec2 uOff0, uOffA, uOffB;
float zemH(float h) { return 1.0 - smoothstep(0.2, 0.34, h); }
vec2 uvZeme(vec3 P) { vec3 q = P - uE; return vec2(dot(q, uR), dot(q, uU)) / (max(dot(q, uF), 0.001) * uTan) * 0.5 + 0.5; }      // kde na zábere leží bod zeme
vec2 sunUv(vec3 p, vec2 off) { vec2 q = p.xz + off * (0.172 - clamp(p.y, 0.0, 0.17)); return vec2(q.x - uSC.x, uSC.y - q.y) / uSC.z + 0.5; }
float sunNow(vec3 p) { return mix(textureLod(uSA, sunUv(p, uOffA), 0.0).r, textureLod(uSB, sunUv(p, uOffB), 0.0).r, uSMix); }
float biele(vec3 c, vec3 lo) { return smoothstep(0.86, 0.96, c.b / max(c.g, 0.004)) * smoothstep(0.9, 0.98, c.r / max(c.g, 0.004)) * smoothstep(1.05, 1.3, c.g / max(lo.g, 0.004)); }
vec3 daylight(vec3 col, vec3 lo, vec3 p, float gr) {          // gr = podiel zeme (0 = koruna, stena, strecha)
  if (uSun < 0.002) return col;
  vec3 x = pow(max(col, vec3(0.0)), vec3(1.32)), k = uAll;
  vec2 s = sunUv(p, vec2(0.0));
  if (p.y < 0.34 && max(abs(s.x - 0.5), abs(s.y - 0.5)) < 0.499) {
    vec3 cn = mix(col, textureLod(uCol, uvZeme(p), 1.6).rgb, 0.5);   // aj z okolia pár bodov, inak bol okraj dlažby zrnitý
    float cz = 1.0 - smoothstep(1.02, 1.1, lo.g / max(lo.b, 0.004));   // asfalt aj v širšom okolí (cesta, parkovisko), nie cestička v tráve
    float nb = biele(cn, lo);   // biela čiara alebo dlažba v tráve: povrch podľa ostrej farby, inak by dostala prepočet trávy a sfialovela
    vec3 lc = mix(lo, col, nb), xl = pow(max(lc, vec3(0.0)), vec3(1.32)), w = vec3((1.0 - smoothstep(0.87, 0.95, lc.r / max(lc.g, 0.004))) * (1.0 - smoothstep(1.0, 1.1, lc.b / max(lc.g, 0.004))), 0.0, 1.0 - smoothstep(1.08, 1.3, lc.g / max(lc.b, 0.004)));
    w.z *= 1.0 - w.x; w.y = 1.0 - w.x - w.z;                      // tráva, piesok, cesta (asfalt v tieni je modrší než zelený, nie tráva)
    float v = textureLod(uSky, s, 0.0).r, low = (1.0 - smoothstep(0.003, 0.01, p.y)) * step(uWat.x, p.x) * step(p.x, uWat.y);   // výška 0 = voda len v páse potoka: asfalt pri hoteli má miestami tiež 0 a ostával neprepočítaný
    float g = gr * smoothstep(0.1, 0.26, v) * (1.0 - low * (1.0 - smoothstep(1.35, 1.65, col.g / max(col.b, 0.004)))) * (1.0 - low * (1.0 - smoothstep(0.62, 0.74, xl.r / max(xl.g, 0.004))));
    vec3 S1 = w.x * vec3(0.345, 0.430, 0.385) + w.y * vec3(0.550, 0.570, 0.585) + w.z * vec3(0.600, 0.640, 0.720), K = 1.0 - S1, S3 = max(v, 0.35) * S1, S = S3;   // S1 = podiel oblohy na otvorenom mieste, K = podiel slnka
    vec2 R = w.x * vec2(0.415, 0.503) + w.y * vec2(0.585, 0.585) + w.z * vec2(0.655, 0.640);
    float L = dot(x.rg / R, vec2(0.5)), sa = 0.5 * (S.r + S.g);
    vec2 u0 = sunUv(p, uOff0); float mb = textureLod(uS0, u0, 3.0).r;
    float m0 = mix(textureLod(uS0, u0, 0.0).r, smoothstep(0.0, 1.0, (L - sa) / (0.5 * (K.r + K.g))), clamp(6.4 * mb * (1.0 - mb), 0.0, 1.0));
    S *= mix(1.0, clamp(dot(xl.rg / R, vec2(0.5)) / max(sa, 0.01), 0.3, 1.25), 1.0 - smoothstep(0.02, 0.25, max(mb, m0)));
    vec3 now = S3 * uSkyT + K * uSunT * sunNow(p), q = now / max(S + K * m0, vec3(0.06));
    float top = max(1.0, 0.5 * (now.r + now.g) / max(L, 0.02));
    vec3 kk = q * min(1.0, top / max(0.5 * (q.r + q.g), 0.001));
    /* asfalt v hlbokom tieni osvetľuje len modrá obloha a po osvetlení by vyšiel bledomodrý: na slnku má svoju neutrálnu sivú (zmerané na zábere 0,65 / 0,66 / 0,65) */
    kk = mix(kk, dot((x * kk).rg, vec2(0.5)) * vec3(0.99, 1.0, 0.985) * uSunT / max(x, vec3(0.004)), w.z * (1.0 - m0) * sunNow(p));
    /* starý tieň a pás okolo jeho hrany: bod v polotieni sa nedá prepočítať presne (mapa a záber sa kryjú na pár centimetrov), po hrane ostával žltkastý lem a vo vnútri tmavší fľak (25. 12. 2026).
       Farba sa preto vezme z okolia (0,7 až 3,4 m), kde je jasné, či bola zem na slnku alebo v tieni; pri hrane aj drobná kresba trávy, hlbšie v tieni ostáva vlastná. Kde čisté okolie nie je
       (škvrnitý tieň koruny), poslúži rozmazaný záber s jasom typickým pre trávu. Cestička a čiary v tráve sa nenahrádzajú. Na asfalte ostanú z bodu záberu škáry, praskliny a čiary: to, čo je tmavšie než asfalt v tieni alebo svetlejšie než asfalt na slnku. */
    float bd = (1.0 - smoothstep(0.92, 0.985, mb)) * mix((1.0 - max(nb, biele(textureLod(uCol, uvZeme(p), 3.0).rgb, lo))) * (1.0 - w.z), 1.0, cz);
    if (bd > 0.01) {
      vec3 cl = xl / max(S + K * textureLod(uS0, u0, 2.4).r, vec3(0.06)), c0 = mix(cl, dot(cl, vec3(0.333)) * vec3(0.99, 1.0, 0.985), w.z), acc = c0 / max(dot(c0.rg / R, vec2(0.5)), 0.02) * now * 0.05, Y = vec3(0.3, 0.6, 0.1);
      float aw = 0.05, best = 0.0, hf = 1.0, tr = smoothstep(0.86, 0.95, lc.r / max(lc.g, 0.004)), blizko = 1.0 - step(60.0, uE.y), hrana = smoothstep(0.015, 0.09, mb); vec2 b0 = uvZeme(p), bq = b0;
      for (int i = 0; i < 12; i++) {                              // pevné smery: keby sa menili bod od bodu, kresba trávy by sa pokrútila
        float u = float(i) * 1.5708 + (i < 4 ? 0.35 : i < 8 ? 1.13 : 0.7); vec3 P = p + vec3(cos(u), 0.0, sin(u)) * (i < 4 ? 0.75 : i < 8 ? 1.3 : 2.1) * mix(1.6, 1.0, hrana);
        vec2 q2 = uvZeme(P), sq = sunUv(P, uOff0); if (min(min(q2.x, q2.y), 1.0 - max(q2.x, q2.y)) < 0.002) continue;
        float ma = textureLod(uS0, sq, 1.5).r, mw = textureLod(uS0, sq, 3.0).r, hs = max(textureLod(uHgt, q2, 1.0).r, textureLod(uHgt, q2, 3.0).r); vec3 c2 = textureLod(uCol, q2, mix(1.0, 4.5, blizko)).rgb, x2 = pow(c2, vec3(1.32));
        vec3 S2 = S3 * mix(1.0, clamp(dot(x2.rg / R, vec2(0.5)) / max(sa, 0.01), 0.3, 1.25), 1.0 - smoothstep(0.02, 0.25, max(mw, ma)));
        vec3 a2 = x2 / max(S2 + K * ma, vec3(0.06)); float db = a2.b / max(a2.g, 0.004) - cl.b / max(cl.g, 0.004);   // susedia s inou farbou (biela čiara pri tráve, piesok pri ceste) sa nepočítajú
        float ok = (1.0 - 0.995 * clamp(9.0 * mw * (1.0 - mw), 0.0, 1.0)) * zemH(uVmax * hs * hs) * (1.0 - abs(tr - smoothstep(0.86, 0.95, c2.r / max(c2.g, 0.004)))) * (1.0 - smoothstep(0.05, 0.14, mix(db, abs(db), w.z))) * (i < 4 ? 1.0 : i < 8 ? 0.7 : 0.4);
        acc += a2 * now * ok; aw += ok; if (ok > best * 1.3 + 0.03) { best = ok; bq = q2; }   // ďalší sused len keď je zreteľne lepší, inak by sa kresba striedala bod od bodu
      }
      if (blizko * best > 0.02) hf = mix(1.0, clamp(pow(dot(textureLod(uCol, bq, 0.0).rgb, Y) / max(dot(textureLod(uCol, bq, 2.0).rgb, Y), 0.02), 1.32), 0.78, 1.24), min(1.0, best * 4.0));
      hf = mix(clamp(pow(dot(col, Y) / max(dot(textureLod(uCol, b0, blizko * 2.0).rgb, Y), 0.02), 1.32), 0.78, 1.24), hf, hrana);
      acc /= aw; vec3 oh = pow(max(cn, vec3(0.0)), vec3(1.32)) / max(S + K * mix(m0, mb, 0.5), vec3(0.06)), ah = acc / now;
      bd *= 1.0 - cz * smoothstep(0.12, 0.26, abs(oh.b / max(oh.g, 0.004) - ah.b / max(ah.g, 0.004)));   // tráva pri obrubníku nesmie dostať farbu cesty
      acc *= min(1.0, 0.6 * (now.r + now.g) / max(dot(acc.rg / R, vec2(0.5)), 0.02));   // najviac o pätinu svetlejšie než bežná zem v tom svetle: na svahu pri potoku mapa tieňa nesedí so záberom a breh večer žiaril nažlto
      if (w.z > 0.01) {
        float al = dot(acc.rg / R, vec2(0.5)) / max(0.5 * (now.r + now.g), 0.02), mr = textureLod(uS0, u0, 0.0).r, sj = 0.5 * (S.r + S.g), kj = 0.5 * (K.r + K.g);
        float ko = pow(dot(col, Y) / max(dot(textureLod(uCol, b0, 3.0).rgb, Y), 0.02), 1.32) / 0.77;   // prasklina je tmavá aj oproti svojmu okoliu, hrana tieňa nie
        float ck = max(clamp(ko, 0.1, 1.0), clamp(L / max(0.85 * al * (sj + kj * clamp(min(mr, mb) - 0.15, 0.0, 1.0)), 0.02), 0.1, 1.0)) * clamp(L / max(1.15 * al * (sj + kj * clamp(max(mr, mb) + 0.15, 0.0, 1.0)), 0.02), 1.0, 1.6);
        hf = mix(hf, (1.0 + (hf - 1.0) * 0.4) * ck, w.z);
      }
      kk = mix(kk, acc * hf / max(x, vec3(0.004)), bd * 0.96);
    }
    k = mix(uAll, kk, g);
  }
  return mix(col, pow(clamp(x * k, 0.0, 1.0), vec3(1.0 / 1.32)), uSun);
}
float loLod(float h) { return h > 60.0 ? 1.5 : 5.0; }              // prehľad kempu má na meter menej bodov než záber miesta
`;
/* Čo je zem a čo koruna: mapa výšok prehľadu má 3,7-krát menej bodov než jeho podrobné diely, hrany korún z nej vyšli hranaté a pri nastavení času svietil okolo stromov
   fialový pás (25. 12. 2026, „veľmi rozpixelované“). Bod pri hrane sa preto zaradí podľa farby: z okolitých bodov mapy majú väčšiu váhu tie, ktoré majú na zábere podobnú farbu.
   zemPri: x = podiel zeme, y = jej výška, z = výška toho, čo nad ňou stojí. loZem: farba okolia len zo zeme (listy v nej menili trávu na piesok a asfalt na fialový). */
const EDGE_GL = `
vec3 zemPri(vec2 uv, vec3 col, float h0) {
  vec2 sz = vec2(textureSize(uHgt, 0)), q = uv * sz - 0.5, b = floor(q), f = q - b;
  vec4 r = vec4(textureLod(uHgt, b / sz, 0.0).r, textureLod(uHgt, (b + vec2(2.0, 0.0)) / sz, 0.0).r, textureLod(uHgt, (b + vec2(0.0, 2.0)) / sz, 0.0).r, textureLod(uHgt, (b + 2.0) / sz, 0.0).r);
  if (max(max(r.x, r.y), max(r.z, r.w)) < 0.072) { h0 = min(h0, 0.2); return vec3(1.0, h0, h0); }                           // v okolí len zem; osamotený bod riedkej vetvičky je tiež zem, inak v prepočte ostal tmavý krížik
  if (min(min(r.x, r.y), min(r.z, r.w)) > 0.2) return vec3(zemH(h0), h0, h0);                                                 // v okolí len koruna
  float a = 0.0, g = 0.0, hg = 0.0, hc = 0.0;
  for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
    vec2 o = vec2(float(i - 1), float(j - 1)), t = (clamp(b + o, vec2(0.0), sz - 1.0) + 0.5) / sz, d = o - f; vec3 e = col - textureLod(uCol, t, 0.0).rgb;
    float s = textureLod(uHgt, t, 0.0).r, h = uVmax * s * s, w = exp(-dot(d, d) * 0.6) * (0.02 + exp(-dot(e, e) * 60.0)), z = zemH(h);
    a += w; g += w * z; hg += w * z * h; hc += w * (1.0 - z) * h;
  }
  return vec3(smoothstep(0.2, 0.8, g / a), g > 0.0 ? hg / g : h0, a > g ? hc / (a - g) : h0);
}
vec3 loZem(vec2 uv, vec3 lo) {
  vec2 sz = vec2(textureSize(uHgt, 0)); float wide = uE.y > 60.0 ? 2.0 : 14.0, cl = uE.y > 60.0 ? 0.7 : 3.0, sw = 0.0, sa = 0.0; vec3 sc = vec3(0.0);
  for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
    vec2 d = vec2(float(i) - 1.5, float(j) - 1.5), t = uv + d * wide / sz; float s = textureLod(uHgt, t, 0.0).r, w = exp(-dot(d, d) * 0.35), g = zemH(uVmax * s * s);
    sa += w; sw += w * g; if (g > 0.0) sc += w * g * textureLod(uCol, t, cl).rgb;
  }
  return sw > sa * 0.999 || sw < sa * 0.02 ? lo : mix(lo, sc / sw, smoothstep(0.02, 0.12, sw / sa));
}
`;
/* tón hodiny podľa výšky slnka (radiány): nízke slnko je slabšie a teplejšie, obloha slabne menej (oko aj foťák sa prispôsobia, preto nie celý pokles) */
export function dayTone(el) {
  const s = Math.sin(Math.max(el, 2 * D2R)) / 0.742, t = clamp((el / D2R - 4) / 26, 0, 1), a = Math.min(1.08, Math.pow(s, 0.3)), b = 0.72 + 0.28 * Math.min(1, s);
  return { sun: [1.1, 0.86, 0.62].map((w) => a * lerp(w, 1, t)), sky: [0.96, 0.98, 1.06].map((w) => b * lerp(w, 1, t)) };
}

/* ---------------- shadery */
const BACK_VS = `
uniform mat4 uInvProj, uCamWorld;
varying vec3 vRay;
void main() {
  vec4 p = uInvProj * vec4(position.xy, 1.0, 1.0);
  vRay = mat3(uCamWorld) * (p.xyz / p.w);
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;
/* uMode 0: jeden záber presne z jeho kamery (farba + hĺbka z mapy výšok); 1: zloženie dvoch prechodových obrazov (uA, uB) aj s ich hĺbkou */
const BACK_FS = SUN_GL + `
uniform sampler2D uT0, uT1, uT2, uT3, uA, uB, uDA, uDB;
uniform vec4 uTR0, uTR1, uTR2, uTR3;
uniform float uDrop, uMix, uMode, uTiles;
uniform vec2 uRes;
uniform mat4 uViewProj;
varying vec3 vRay;
` + EDGE_GL + `
vec4 tile(sampler2D t, vec4 r, vec2 uv) {
  vec2 s = (uv - r.xy) / max(r.zw - r.xy, vec2(1e-6));
  vec3 c = texture2D(t, clamp(s, 0.0, 1.0)).rgb;
  float ok = (r.x >= 0.0 && s.x >= 0.0 && s.y >= 0.0 && s.x <= 1.0 && s.y <= 1.0) ? 1.0 : 0.0;
  return vec4(c, ok);
}
void main() {
  if (uMode > 0.5) {               // alfa = dôvera pixelu; kde má jeden obraz len výplň alebo podklad, prednosť má skutočný pixel druhého aj na začiatku prelínania
    vec2 s = gl_FragCoord.xy / uRes;
    vec4 a = texture2D(uA, s), b = texture2D(uB, s);
    float wa = a.a * (1.0 - uMix * b.a), wb = b.a * (1.0 - (1.0 - uMix) * a.a), w = wa + wb;
    vec3 col = w > 0.0001 ? (a.rgb * wa + b.rgb * wb) / w : vec3(0.62, 0.66, 0.58);
    float da = texture2D(uDA, s).r, db = texture2D(uDB, s).r;
    gl_FragDepth = wa >= wb ? da : db;
    gl_FragColor = vec4(col, 1.0);
    return;
  }
  vec3 d = normalize(vRay);
  float z = dot(d, uF);
  vec2 uv = vec2(dot(d, uR), dot(d, uU)) / (max(z, 1e-4) * uTan) * 0.5 + 0.5;
  vec2 uc = clamp(uv, 0.0, 1.0);
  float outside = max(max(-uv.x, uv.x - 1.0), max(-uv.y, uv.y - 1.0));
  vec3 col = texture2D(uCol, uc).rgb;
  if (uTiles > 0.5) {
    vec4 q0 = tile(uT0, uTR0, uv), q1 = tile(uT1, uTR1, uv), q2 = tile(uT2, uTR2, uv), q3 = tile(uT3, uTR3, uv);
    col = mix(col, q0.rgb, q0.a); col = mix(col, q1.rgb, q1.a); col = mix(col, q2.rgb, q2.a); col = mix(col, q3.rgb, q3.a);
  }
  if (outside > 0.0) col = mix(col, textureLod(uCol, uc, 6.0).rgb * 0.94, smoothstep(0.0, 0.015, outside));   // mimo záberu: rozmazané pokračovanie okraja
  float hs = texture2D(uHgt, uc).r, h = uVmax * hs * hs - uDrop;
  float dep = 1.0;
  vec3 zk = d.y < -0.004 ? zemPri(uc, col, h + uDrop) : vec3(0.0, 99.0, 99.0);   // hrana koruny podľa farby: farebná plocha parcely aj tieň sa držia toho, čo je na zábere
  if (outside <= 0.0 && d.y < -0.004) {
    h = (zk.x > 0.5 ? zk.y : zk.z) - uDrop;
    float t = (h - uE.y) / d.y;
    vec4 c = uViewProj * vec4(uE + d * t, 1.0);
    dep = clamp(c.z / c.w * 0.5 + 0.5, 0.0, 1.0);
  }
  gl_FragDepth = dep;
  if (uSun > 0.002) {
    if (d.y < -0.004) { float y = zk.x > 0.0 ? zk.y : zk.z; col = daylight(col, loZem(uc, textureLod(uCol, uc, loLod(uE.y)).rgb), vec3((uE + d * ((y - uE.y) / d.y)).xz, y).xzy, zk.x); }
    else col = daylight(col, col, vec3(0.0, 99.0, 0.0), 0.0);
  }
  gl_FragColor = vec4(col, 1.0);
}`;
/* reliéf záberu: mriežka v súradniciach obrazu, každý vrchol tam, kde bod zachytila kamera záberu (mapa výšok);
   trojuholníky cez skok v hĺbke (okraj koruny, strecha pred trávnikom) sa v hlavnej vrstve vynechajú, aby sa obraz neťahal ako záves;
   kreslia sa len ako výplň pod ňou (FILL, bez hĺbky, dôvera podľa natiahnutia): pri pohľade blízko záberu sú presné, bez nich mali hrany zuby v tvare mriežky.
   vAcc = ako presne výplň sedí z terajšej kamery: o koľko css px je skok na obrazovke dlhší než jedna bunka v rovnakej vzdialenosti (z kamery záberu ~0);
   krátke natiahnutie v jemnej kresbe (koruny) nevidno, pás dlhší než ~25 px ustúpi podkladu z prehľadu, ak je, inak má takmer nulovú dôveru a prednosť dostane druhý záber */
const RELIEF_VS = `
uniform sampler2D uHgt;
uniform vec3 uE, uR, uU, uF;
uniform float uTan, uVmax, uStep;
uniform vec2 uPx;
varying vec2 vUv;
varying float vJump;
varying vec3 vW;
#ifdef FILL
varying float vAcc;
vec2 scr(vec3 w) { vec4 c = projectionMatrix * viewMatrix * vec4(w, 1.0); return c.w > 1e-4 ? c.xy / c.w * uPx : vec2(1e7); }
#endif
vec3 dir(vec2 q) { return normalize(uF + (q.x * 2.0 - 1.0) * uTan * uR + (q.y * 2.0 - 1.0) * uTan * uU); }
vec3 rec(vec2 q) {
  float s = textureLod(uHgt, q, 0.0).r, h = uVmax * s * s;
  vec3 d = dir(q);
  float t = d.y < -0.003 ? (h - uE.y) / d.y : 4000.0;
  return uE + d * min(t, 4000.0);
}
void main() {
  vUv = uv;
  vec3 p = rec(uv); vW = p;
  vec3 a = rec(uv + vec2(uStep, 0.0)), b = rec(uv - vec2(uStep, 0.0)), c = rec(uv + vec2(0.0, uStep)), e = rec(uv - vec2(0.0, uStep));
  float dp = distance(p, uE);
  vJump = max(max(distance(a, p), distance(b, p)), max(distance(c, p), distance(e, p))) / max(dp, 0.1);
#ifdef FILL
  vec2 sp = scr(p);
  float sj = max(max(length(scr(a) - sp), length(scr(b) - sp)), max(length(scr(c) - sp), length(scr(e) - sp)));
  float s0 = max(length(scr(uE + dir(uv + vec2(uStep, 0.0)) * dp) - sp), length(scr(uE + dir(uv + vec2(0.0, uStep)) * dp) - sp));
  vAcc = 1.0 - smoothstep(12.0, 40.0, sj - s0);
#endif
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const RELIEF_FS = SUN_GL + `
varying vec3 vW;
uniform float uCut;
varying vec2 vUv;
varying float vJump;
#ifdef FILL
varying float vAcc;
#endif
void main() {
#ifdef FILL
  if (vJump <= uCut) discard;
  gl_FragColor = vec4(daylight(texture2D(uCol, vUv).rgb, textureLod(uCol, vUv, loLod(uE.y)).rgb, vW, zemH(vW.y)), max(vAcc, 0.01));   // výplň cez skok v hĺbke: dôvera podľa toho, ako veľmi je z terajšej kamery natiahnutá
#else
  if (vJump > uCut) discard;
  gl_FragColor = vec4(daylight(texture2D(uCol, vUv).rgb, textureLod(uCol, vUv, loLod(uE.y)).rgb, vW, zemH(vW.y)), 1.0);
#endif
}`;

/* pokoj medzi zábermi (29. 12. 2026: „otáčanie zastaví v ktoromkoľvek uhle“): každý bod plátna si nájde svoj povrch v zábere sám, lúč z terajšej kamery ide po mape výšok.
   Mriežka reliéfu na to nestačí, v pohybe jej zuby nevidno, na stojacom obraze áno. Bod nad povrchom, ktorý kamera záberu videla, je voľný priestor; pod ním je
   povrch alebo miesto, kam záber nevidel (za korunou, za stenou): také dostane malú dôveru a rozhodne druhý záber. Alfa = dôvera, hĺbka = nájdený bod. */
const MARCH_FS = SUN_GL + `
varying vec3 vRay;
uniform vec3 uCam;
uniform vec2 uTx;
uniform mat4 uViewProj;
vec3 pr(vec3 P) { vec3 q = P - uE; float z = max(dot(q, uF), 0.01); return vec3(vec2(dot(q, uR), dot(q, uU)) / (z * uTan) * 0.5 + 0.5, z); }
float vys(vec2 q) { float s = textureLod(uHgt, q, 0.0).r; return uVmax * s * s; }
float mimo(vec2 q) { return max(max(-q.x, q.x - 1.0), max(-q.y, q.y - 1.0)); }
float skok(vec2 q) { float a = vys(q + vec2(uTx.x, 0.0)), b = vys(q - vec2(uTx.x, 0.0)), c = vys(q + vec2(0.0, uTx.y)), e = vys(q - vec2(0.0, uTx.y)); return max(max(a, b), max(c, e)) - min(min(a, b), min(c, e)); }
void main() {
  vec3 d = normalize(vRay);
  if (d.y > -0.02) { gl_FragColor = vec4(0.0); gl_FragDepth = 1.0; return; }
  float s1 = -uCam.y / d.y, s0 = max(0.5, (24.0 - uCam.y) / d.y), pf = 1.0, ps = s0, hit = -1.0, dov = 0.0, zac = 1.0, sf = -1.0;
  for (int i = 0; i <= KROKY; i++) {
    float s = mix(s0, s1, float(i) / float(KROKY)); vec3 P = uCam + d * s, q = pr(P);
    if (mimo(q.xy) > 0.0) { pf = 1.0; ps = s; continue; }
    float f = P.y - vys(q.xy);
    if (f <= 0.0005 && pf > 0.0005) {
      float a = ps, b = s;
      for (int j = 0; j < 7; j++) { float m = (a + b) * 0.5; vec3 M = uCam + d * m; if (M.y - vys(pr(M).xy) > 0.0005) a = m; else b = m; }
      vec2 h = pr(uCam + d * b).xy; float k = skok(h);
      if (k < 1.1) { hit = b; dov = (1.0 - 0.7 * smoothstep(0.15, 1.1, k)) * zac; break; }
      if (sf < 0.0) sf = b;
      zac = 0.35;
    }
    pf = f; ps = s;
  }
  vec3 vypln = vec3(0.0); float vn = 0.0;
  if (hit < 0.0) {                       // zem za korunou, ktorú tento záber nevidel: farba najbližšej viditeľnej zeme vedľa, nie rozťahané lístie
    hit = s1; dov = 0.03;
    if (sf > 0.0) { vec2 h = pr(uCam + d * sf).xy; float r = 3.0; for (int j = 0; j < 6; j++) { for (int i = 0; i < 12; i++) { float u = float(i) * 0.5236 + float(j) * 0.26; vec2 g = h + vec2(cos(u), sin(u)) * uTx * r; if (mimo(g) < 0.0 && vys(g) < 0.5 && skok(g) < 0.4) { vypln += textureLod(uCol, g, 2.0).rgb; vn += 1.0; } } if (vn > 2.0) break; r *= 1.7; } }
  }
  vec3 P = uCam + d * hit; vec2 q = pr(P).xy;
  float von = mimo(q), kraj = smoothstep(0.0, 0.03, -von), lod = von > 0.0 ? 4.0 : 0.0; q = clamp(q, 0.0, 1.0);   // mimo záberu: rozmazané pokračovanie okraja, platí len tam, kde nevidel ani druhý záber
  vec4 c = uViewProj * vec4(P, 1.0); gl_FragDepth = clamp(c.z / c.w * 0.5 + 0.5, 0.0, 1.0);
  gl_FragColor = vec4(daylight(vn > 0.0 ? vypln / vn : textureLod(uCol, q, lod).rgb, textureLod(uCol, q, loLod(uE.y)).rgb, P, zemH(P.y)), max(0.004, dov * kraj));
}`;

/* zloženie až troch takých obrazov (dva susedné smery a pohľad zhora): kde našli to isté miesto, prelnú sa; kde nie, platí najdôveryhodnejší (žiadne dvojité koruny) */
const SLOZ_FS = `
uniform sampler2D uA, uB, uC, uDA, uDB, uDC;
uniform vec3 uVahy;
uniform vec2 uRes;
void main() {
  vec2 s = gl_FragCoord.xy / uRes; vec4 a = texture2D(uA, s), b = texture2D(uB, s), c = texture2D(uC, s);
  vec3 d = vec3(texture2D(uDA, s).r, texture2D(uDB, s).r, texture2D(uDC, s).r), z = 1.0 / max(1.0 - d, vec3(1e-6)), al = vec3(a.a, b.a, c.a), pot = vec3(1.0);
  /* koruna, ktorá je len v jednom zo záberov (v druhom ju render skryl alebo je mimo neho): kde druhý záber spoľahlivo vidí za ňu, platí on, a to celou plochou. Predtým z toho ostali kusy lístia na tráve */
  for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) if (i != j && uVahy[j] > 0.0 && al[i] > 0.0 && al[j] > 0.5 && z[j] > z[i] * 1.03) pot[i] *= 1.0 - smoothstep(0.12, 0.3, uVahy[j] / (uVahy[i] + uVahy[j]));
  vec3 w = al * max(pot, vec3(0.001)) * uVahy;
  float m = max(w.x, max(w.y, w.z)); int i = w.x >= m ? 0 : w.y >= m ? 1 : 2; float zn = i == 0 ? z.x : i == 1 ? z.y : z.z;
  vec3 k = w * max(1.0 - smoothstep(vec3(0.004), vec3(0.012), abs(z - zn) / max(z, vec3(zn))), smoothstep(vec3(0.8), vec3(1.0), w / max(m, 1e-9)));
  gl_FragDepth = i == 0 ? d.x : i == 1 ? d.y : d.z;
  gl_FragColor = vec4(m > 0.0 ? (a.rgb * k.x + b.rgb * k.y + c.rgb * k.z) / (k.x + k.y + k.z) : vec3(0.62, 0.66, 0.58), 1.0);
}`;

/* o: { renderer, camera, man (camp.json fotky), free() -> {x0, y0, x1, y1} voľná časť plátna v css px (nezakrytá panelmi) }
   Otočný stojan (17. 12. 2026, „chcem ten kemp otáčateľný a použiteľný v kvalite fotiek“): prehľad kempu aj každé miesto majú zábery
   dookola (k = 0…7 po 45°, k = 0 z juhu) a zhora (k = 8). Pohľad je daný azimutom a (odkiaľ sa kamera pozerá, od severu v smere hodín)
   a náklonom t (0 = šikmo z kruhu, 1 = zhora).
   - do strán: kamera ide po kruhu, medzi zábermi sa kreslia dva susedné ako reliéf; prehľad po pustení dobehne na najbližší záber, miesto ostane stáť
     v ľubovoľnom uhle aj náklone (29. 12. 2026) a stojaci obraz sa zo susedných záberov poskladá bod po bode (MARCH_FS)
   - zhora: kamera stojí v oku záberu zhora a len sa pootočí okolo osi pohľadu, obraz je preto presný pri každom natočení
   - náklon: oblúk od záberu na kruhu k záberu zhora, oba sa prelínajú ako reliéf
   V prehľade ostáva pri otáčaní a nakláňaní bod zeme v strede voľnej časti plátna na mieste a v rovnakej mierke (px na meter),
   kemp sa teda otáča okolo toho, na čo sa hosť práve pozerá. Pri mieste je tým bodom stred miesta. */
export function createPhotos(o) {
  const { renderer, camera, man } = o, canvas = renderer.domElement;
  const BASE = new URL(man.dir || 'fotky/', SCRIPT || location.href).href, EXT = man.ext || 'webp', VMAX = man.vmax || 40, TAN = man.tan || 0.75;
  const coarse = matchMedia('(pointer: coarse)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)');
  /* ---------- otočné stojany: c = stred, caps[k] = kamery záberov, ring = vyrenderované smery dookola, top = záber zhora (ak je) */
  const DIELY = new Set(man.diely || []);
  function rigOf(id, c, eyes, tan, names, have, ov) {
    const e0 = eyes[0], a0 = Math.atan2(e0[0] - c.x, -(e0[2] - c.z)) / D2R, dh = Math.hypot(e0[0] - c.x, e0[2] - c.z);
    const caps = eyes.map((e, k) => Object.assign(capture(e, [c.x, 0, c.z], tan), { name: names[k], k, ov }));
    const hv = [...new Set(have)].filter((k) => k < eyes.length).sort((a, b) => a - b);
    return { id, c, a0, dh, h: e0[1], tan, caps, ov, ring: hv.filter((k) => k < 8), top: hv.includes(8) && caps[8] ? caps[8] : null };
  }
  const PO = man.prehlad, SM = PO.smery || [{ img: PO.img || 'kemp', eye: PO.eye, diely: PO.diely }];
  const OVR = rigOf('', new THREE.Vector3(PO.ciel[0], 0, PO.ciel[2]), SM.map((s) => s.eye), PO.tan, SM.map((s, k) => s.img || (k ? 'kemp' + k : 'kemp')), PO.have || [0], true);
  if (!OVR.ring.length) OVR.ring = [0];
  OVR.caps.forEach((cp, k) => {                // podrobné diely každého smeru prehľadu (mriežka n × n v plnom rozlíšení), len vyrenderované
    const g = SM[k].diely || (k === 0 ? PO.diely : null); cp.res = PO.res || 2048; cp.near = 20; cp.far = 4000; cp.tiles = [];
    if (g) for (let j = 0; j < g.n; j++) for (let i = 0; i < g.n; i++) {
      const name = cp.name + '-' + i + j; if (!DIELY.has(name)) continue;
      const x0 = g.x0 + i * g.px, y0 = g.y0 + j * g.px; cp.tiles.push({ name, rect: [x0 / g.res, y0 / g.res, (x0 + g.px) / g.res, (y0 + g.px) / g.res] });
    }
    cp.tres = cp.tiles.length ? g.res : cp.res;
  });
  const OV = OVR.caps[0];                      // pôvodný prehľad z juhu: podklad, kým iný záber nie je načítaný
  const PL = {};
  Object.keys(man.miesta || {}).forEach((id) => {
    const m = man.miesta[id]; if (!m.have || !m.have.length) return;
    const P = rigOf(id, new THREE.Vector3(m.c[0], 0, m.c[1]), m.eye, TAN, m.eye.map((_, k) => id.toLowerCase() + '-' + k), m.have, false);
    if (!P.ring.length) return;
    P.caps.forEach((cp) => { cp.near = Math.max(0.3, P.dh * 0.03); cp.far = P.dh * 40; });
    PL[id] = P;
  });
  const angOf = (P, k) => P.a0 + 45 * k;
  const eyeAt = (P, a) => new THREE.Vector3(P.c.x + Math.sin(a * D2R) * P.dh, P.h, P.c.z - Math.cos(a * D2R) * P.dh);
  const onCap = (P, a) => { const k = P.ring.find((q) => Math.abs(wrap(a - angOf(P, q))) < 1e-3); return k === undefined ? null : k; };
  const lerpA = (a, b, t) => a + wrap(b - a) * t;
  /* ---------- pohľady: presný záber alebo kamera medzi zábermi (r, u, f, E, tan ako pri zábere; uvOf s ňou počíta rovnako) */
  function capQ(E, Q, tan) {
    return { E, Q, tan, r: new THREE.Vector3(1, 0, 0).applyQuaternion(Q), u: new THREE.Vector3(0, 1, 0).applyQuaternion(Q), f: new THREE.Vector3(0, 0, -1).applyQuaternion(Q) };
  }
  function ringView(P, a) { const k = onCap(P, a); return k != null ? P.caps[k] : capture(eyeAt(P, a).toArray(), [P.c.x, 0, P.c.z], P.tan); }
  function topView(P, a) {                     // záber zhora pootočený tak, aby hore na obraze bol smer, ktorým sa pozerá kamera z azimutu a
    const T = P.top; if (Math.abs(wrap(a - angOf(P, 0))) < 1e-3) return T;
    const f = T.f, w = new THREE.Vector3(-Math.sin(a * D2R), 0, Math.cos(a * D2R)), u = w.addScaledVector(f, -w.dot(f)).normalize(), r = new THREE.Vector3().crossVectors(f, u);
    return capQ(T.E.clone(), new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(r, u, f.clone().negate())), T.tan);
  }
  function viewAt(P, a, t) {
    if (!(t > 0) || !P.top) return ringView(P, a);
    if (t >= 1) return topView(P, a);
    const A = ringView(P, a), B = topView(P, a);
    return capQ(zoomArc(P.c, A.E, B.E)(t), A.Q.clone().slerp(B.Q, t), P.tan);
  }

  /* ---------- textúry: farba s mipmapami (rozmazaný okraj, zmenšenie), mapa výšok bez nich */
  const loader = new THREE.TextureLoader(); loader.setCrossOrigin('anonymous');
  const aniso = Math.min(4, renderer.capabilities.getMaxAnisotropy());
  /* obraz sa rozbaľuje mimo hlavného vlákna (createImageBitmap): záber 2048 px inak na slabšom telefóne zastavil stránku na pol sekundy.
     Prevrátenie zvisle musí vedieť urobiť prehliadač (starší iPhone ho nepozná, overí sa na dvoch bodoch), inak sa načíta ako doteraz. */
  const BMP = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
  const bmpOk = typeof createImageBitmap !== 'function' || !/^http/.test(BASE) ? Promise.resolve(false) : (async () => {
    try {
      const d = new ImageData(new Uint8ClampedArray([255, 0, 0, 255, 0, 0, 255, 255]), 1, 2), c = document.createElement('canvas'); c.width = 1; c.height = 2; const g = c.getContext('2d'); g.putImageData(d, 0, 0);
      const bl = await new Promise((r) => c.toBlob(r)), b = await createImageBitmap(bl, BMP); g.clearRect(0, 0, 1, 2); g.drawImage(b, 0, 0); return g.getImageData(0, 0, 1, 1).data[2] > 200;
    } catch (e) { return false; }
  })();
  const pull = async (url, signal) => { const r = await fetch(url, { signal }); if (!r.ok) throw new Error('záber ' + r.status); const t = new THREE.Texture(await createImageBitmap(await r.blob(), BMP)); t.flipY = false; return t; };
  function texLoad(url, color, signal) {
    return bmpOk.then((yes) => (yes ? pull(url, signal) : new Promise((ok, no) => loader.load(url, ok, undefined, no)))).then((t) => new Promise((ok, no) => {
      try {
        t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.magFilter = THREE.LinearFilter;
        t.generateMipmaps = color; t.minFilter = color ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = color ? aniso : 1;
        t.needsUpdate = true; renderer.initTexture(t); ok(t);
      } catch (e) { no(e); }
    }));
  }
  /* grafická karta drží len posledné zábery: miest (~11 MB), smerov prehľadu (~22 MB) a podrobných dielov (~22 MB) */
  const store = new Map(), cpu = new Map(); let tick = 0;
  const KEEP = { p: coarse ? 5 : 9, o: coarse ? 3 : 4, t: coarse ? 4 : 6, m: coarse ? 24 : 45 };
  /* Malé verzie (fotky/m, mená s vlnovkou): všetky smery miesta naraz, asi 0,5 MB. Otáčanie s nimi nikdy nečaká na sieť ani neostane na roztiahnutom zábere;
     ostrý záber sa stiahne pre smer, na ktorom obraz zastal, a sám ho vymení (29. 12. 2026: „nestíha sa to načítať a zostane to rozmazané“). */
  const MALE = !!man.male, maly = (name) => '~' + name;
  const OVN = new Set(OVR.caps.map((c) => c.name));
  const poolOf = (name) => (name[0] === '~' ? 'm' : OVN.has(name) ? 'o' : /^kemp\d?-\d\d$/.test(name) ? 't' : 'p');
  function get(name, height = true) {
    let s = store.get(name); if (s && s.err && performance.now() > s.err) { store.delete(name); s = null; }
    if (!s) {
      s = { name, used: ++tick, pool: poolOf(name), ctl: typeof AbortController === 'function' ? new AbortController() : null }; const sig = s.ctl ? s.ctl.signal : undefined, m = name[0] === '~' ? BASE + 'm/' + name.slice(1) : null;
      /* ostrý obraz sa ukáže hneď, ako dorazí: kým sa sťahuje jeho mapa výšok (pri celom kempe je dvakrát väčšia než obraz), poslúži výška z malej verzie (cudzia = požičaná) */
      const vys = () => texLoad(m ? m + '.v.webp' : BASE + name + '.v.png', false, sig), hp = height ? vys() : Promise.resolve(null); hp.catch(() => {});
      s.p = texLoad(m ? m + '.webp' : BASE + name + '.' + EXT, true, sig).then((col) => {
        s.col = col; const z = height && !m ? have(maly(name)) : null; if (!z) return hp.then((h) => { s.hgt = h; s.ok = true; return s; });
        s.hgt = z.hgt; s.cudzia = true; s.ok = true;
        const dopln = (h) => { if (store.get(name) !== s) { h.dispose(); return; } s.hgt = h; s.cudzia = false; }; hp.then(dopln, () => { setTimeout(() => { if (store.get(name) === s) vys().then(dopln, () => {}); }, 3000); });
        return s;
      });
      s.p.catch(() => { s.err = performance.now() + 1000; });   // výpadok: o sekundu sa smie skúsiť znova (obraz v pokoji si záber pýta, kým ho nemá)
      store.set(name, s);
      const old = [...store.values()].filter((x) => x.ok && x.pool === s.pool).sort((a, b) => a.used - b.used);
      while (old.length > KEEP[s.pool]) { const x = old.shift(); if (inUse(x.name) || (x.pool === 'm' && (store.get(x.name.slice(1)) || {}).cudzia)) continue; [x.col, x.cudzia ? null : x.hgt].forEach((t) => { if (!t) return; forget(t); t.dispose(); if (t.image && t.image.close) t.image.close(); }); store.delete(x.name); cpu.delete(x.name); }
    }
    s.pre = false; s.used = ++tick; return s.p;
  }
  /* materiály si pamätajú posledné zábery aj vtedy, keď ich práve nekreslia: odkaz na uvoľnený záber sa zmaže, inak by ho karta chcela nahrať znova */
  function forget(t) { [back, relA, relB, filA, filB].forEach((m) => { const u = m.material.uniforms; for (const n in u) if (u[n] && u[n].value === t) u[n].value = null; }); }
  const have = (name) => { const s = store.get(name); return s && s.ok ? s : null; };
  const best = (name) => have(name) || have(maly(name));      // čo sa dá hneď kresliť: ostrý záber, inak jeho malá verzia
  const rych = (name) => (best(name) ? Promise.resolve(best(name)) : MALE ? get(maly(name)).catch(() => get(name)) : get(name));
  const brzo = (name) => {                                     // príchod na miesto: ostrý záber; keď nie je do 0,3 s, stačí malý a ostrý sa doplní
    const f = get(name); if (!MALE || have(name)) return f;
    return new Promise((ok, no) => { let z = 0; const zle = (e) => { if (++z > 1) no(e); }; f.then(ok, zle); setTimeout(() => { if (!have(name)) get(maly(name)).then(ok, zle); }, 300); });
  };
  const dopredu = (name) => { const s0 = store.get(name), p = get(name), s = store.get(name); if (s !== s0) s.pre = true; return p; };   // len do zásoby: dá sa zrušiť
  /* cieľ pohybu: ostrý záber sa začne sťahovať hneď a sťahovanie do zásoby (preletené smery) sa zastaví, aby mu nebralo sieť */
  function ciel(cap) {
    store.forEach((s, n) => { if (s.pre && !s.ok && !s.err && s.ctl && n !== cap.name) { store.delete(n); s.ctl.abort(); } }); get(cap.name).catch(() => {});
  }

  /* výšky záberov prehľadu aj v pamäti procesora: ťuk trafí to, čo je na obraze (strecha chatky, nie trávnik pod ňou).
     Ak sa obraz nedá prečítať (stránka otvorená z disku), nedá sa ani nahrať do WebGL: prehliadka ostane živá. */
  function cpuOf(cap) {
    let c = cpu.get(cap.name); if (c) return c;
    const s = have(cap.name); if (!s || !s.hgt) return null;
    const img = s.hgt.image, w = img.width, h = img.height, cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const g = cv.getContext('2d', { willReadFrequently: true }); if (!s.hgt.flipY) g.setTransform(1, 0, 0, -1, 0, h); g.drawImage(img, 0, 0); const d = g.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
    for (let i = 0; i < a.length; i++) a[i] = d[i * 4];
    c = { a, w, h }; if (!s.cudzia) cpu.set(cap.name, c); return c;
  }

  /* ---------- nastavenie času */
  const watX = o.water || new THREE.Vector2(-1e6, 1e6);   // pás potoka (x od – do v metroch)
  const TI = man.tiene && man.tiene.hodiny && man.tiene.hodiny.length ? man.tiene : null;
  const SU = { uS0: { value: null }, uSky: { value: null }, uSA: { value: null }, uSB: { value: null }, uSun: { value: 0 }, uSMix: { value: 1 }, uWat: { value: watX }, uSC: { value: TI ? new THREE.Vector3(TI.c[0], TI.c[1], TI.s) : new THREE.Vector3(0, 0, 1) },
    uSkyT: { value: new THREE.Vector3(1, 1, 1) }, uSunT: { value: new THREE.Vector3(1, 1, 1) }, uAll: { value: new THREE.Vector3(1, 1, 1) }, uOff0: { value: new THREE.Vector2() }, uOffA: { value: new THREE.Vector2() }, uOffB: { value: new THREE.Vector2() } };
  const offOf = (el, az) => [Math.sin(az) / Math.tan(el), -Math.cos(az) / Math.tan(el)];
  if (man.slnko) SU.uOff0.value.fromArray(offOf(man.slnko.el * D2R, man.slnko.az * D2R));
  const tie = new Map(); let dayT = null, daySeq = 0;
  function tieLoad(name) {                // mapa tieňov (jedna zložka, 2–4 MB na karte); drží sa posledných šesť hodín
    let s = tie.get(name);
    if (!s) {
      s = { used: 0 }; tie.set(name, s);
      s.p = new Promise((ok, no) => loader.load(BASE + TI.dir + name + '.webp', (t) => {
        t.colorSpace = THREE.NoColorSpace; t.format = THREE.RedFormat; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.magFilter = THREE.LinearFilter;
        t.generateMipmaps = name === 'zaklad'; t.minFilter = t.generateMipmaps ? THREE.LinearMipmapNearestFilter : THREE.LinearFilter; t.needsUpdate = true; renderer.initTexture(t); s.t = t; ok(t);
      }, undefined, no));
      s.p.catch(() => { if (tie.get(name) === s) tie.delete(name); });
      const old = [...tie.entries()].filter(([n, x]) => x.t && n[0] === 'h' && x.t !== SU.uSA.value && x.t !== SU.uSB.value).sort((a, b) => a[1].used - b[1].used);
      while (old.length > 6) { const [n, x] = old.shift(); x.t.dispose(); tie.delete(n); }
    }
    s.used = ++tick; return s.p;
  }
  /* d = null (späť na záber, ako bol vyrenderovaný) alebo { key: 'h0800', el, az } v radiánoch; vráti true, keď sa hodina ukazuje */
  function setDay(d) {
    if (!TI) return Promise.resolve(false); const my = ++daySeq, now = () => performance.now(), v3 = (u) => u.value.toArray();
    const go = (to) => { dayT = { t0: now(), dur: calm.matches ? 0 : 260, s0: SU.uSun.value, s1: to.sun, a: [v3(SU.uSkyT), v3(SU.uSunT), v3(SU.uAll)], b: to.tone }; };
    if (!d) { go({ sun: 0, tone: [v3(SU.uSkyT), v3(SU.uSunT), v3(SU.uAll)] }); return Promise.resolve(true); }
    return Promise.all([tieLoad('zaklad'), tieLoad('obloha'), tieLoad(d.key)]).then(([s0, sky, tx]) => {
      if (my !== daySeq) return false; SU.uS0.value = s0; SU.uSky.value = sky;
      const first = !SU.uSB.value || SU.uSun.value < 0.002, off = offOf(Math.max(d.el, 3 * D2R), d.az);
      if (first) { SU.uSA.value = tx; SU.uOffA.value.fromArray(off); } else { SU.uSA.value = SU.uSB.value; SU.uOffA.value.copy(SU.uOffB.value); }
      SU.uSB.value = tx; SU.uOffB.value.fromArray(off); SU.uSMix.value = first ? 1 : 0;
      const q = dayTone(d.el), low = lerp(0.6, 1, clamp((d.el / D2R - 6) / 9, 0, 1)), tone = [q.sky, q.sun, q.sun.map((w, i) => low * (0.6 * w + 0.4 * q.sky[i]))];   // skoro ráno a večer je takmer všetko v dlhých tieňoch: stlmí sa aj okolie, pre ktoré mapa tieňov nie je
      if (first) { SU.uSkyT.value.fromArray(tone[0]); SU.uSunT.value.fromArray(tone[1]); SU.uAll.value.fromArray(tone[2]); }
      go({ sun: 1, tone }); return true;
    });
  }
  function dayTick(now) {
    if (!dayT) return; const T = dayT, t = T.dur ? clamp((now - T.t0) / T.dur, 0, 1) : 1, e = t * t * (3 - 2 * t);
    SU.uSun.value = lerp(T.s0, T.s1, e); SU.uSMix.value = Math.max(SU.uSMix.value, T.s1 ? e : 0);
    [SU.uSkyT, SU.uSunT, SU.uAll].forEach((u, i) => u.value.set(lerp(T.a[i][0], T.b[i][0], e), lerp(T.a[i][1], T.b[i][1], e), lerp(T.a[i][2], T.b[i][2], e)));
    if (t >= 1) dayT = null;
  }

  /* ---------- obraz na pozadí (celé plátno) */
  const U = {
    ...SU,
    uCol: { value: null }, uHgt: { value: null }, uT0: { value: null }, uT1: { value: null }, uT2: { value: null }, uT3: { value: null },
    uTR0: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR1: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR2: { value: new THREE.Vector4(-1, 0, 0, 0) }, uTR3: { value: new THREE.Vector4(-1, 0, 0, 0) },
    uA: { value: null }, uB: { value: null }, uDA: { value: null }, uDB: { value: null },
    uE: { value: new THREE.Vector3() }, uR: { value: new THREE.Vector3() }, uU: { value: new THREE.Vector3() }, uF: { value: new THREE.Vector3() },
    uTan: { value: 1 }, uVmax: { value: VMAX }, uDrop: { value: 0.05 }, uMix: { value: 0 }, uMode: { value: 0 }, uTiles: { value: 0 },
    uRes: { value: new THREE.Vector2(1, 1) }, uViewProj: { value: new THREE.Matrix4() }, uInvProj: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() },
  };
  const back = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: U, vertexShader: BACK_VS, fragmentShader: BACK_FS, depthTest: true, depthFunc: THREE.AlwaysDepth, depthWrite: true, toneMapped: false }));
  back.frustumCulled = false; back.renderOrder = -1e6; back.raycast = () => {}; back.name = 'fotka'; back.visible = false;

  /* ---------- reliéf pre prechody */
  const N = coarse ? 192 : 288, grid = new THREE.PlaneGeometry(1, 1, N, N);
  function reliefMat() {
    const u = { ...SU, uHgt: { value: null }, uCol: { value: null }, uE: { value: new THREE.Vector3() }, uR: { value: new THREE.Vector3() }, uU: { value: new THREE.Vector3() }, uF: { value: new THREE.Vector3() },
      uTan: { value: 1 }, uVmax: { value: VMAX }, uStep: { value: 1 / N }, uCut: { value: 0.09 }, uPx: { value: new THREE.Vector2(1, 1) } };
    return new THREE.ShaderMaterial({ uniforms: u, vertexShader: RELIEF_VS, fragmentShader: RELIEF_FS, side: THREE.DoubleSide, toneMapped: false });
  }
  const fillMat = (m) => new THREE.ShaderMaterial({ uniforms: m.uniforms, defines: { FILL: 1 }, vertexShader: RELIEF_VS, fragmentShader: RELIEF_FS, side: THREE.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false });
  function setCap(u, cap, s) { u.uE.value.copy(cap.E); u.uR.value.copy(cap.r); u.uU.value.copy(cap.u); u.uF.value.copy(cap.f); u.uTan.value = cap.tan; u.uCol.value = s.col; u.uHgt.value = s.hgt; }
  const relA = new THREE.Mesh(grid, reliefMat()), relB = new THREE.Mesh(grid, reliefMat());
  const filA = new THREE.Mesh(grid, fillMat(relA.material)), filB = new THREE.Mesh(grid, fillMat(relB.material));   // zdieľa uniformy s hlavnou vrstvou
  [relA, relB, filA, filB].forEach((m) => { m.frustumCulled = false; });
  filA.renderOrder = filB.renderOrder = -0.5;   // výplň, potom hlavná vrstva (prepíše výplň všade, kde je)
  relA.fill = filA; relB.fill = filB;
  const sceneA = new THREE.Scene(), sceneB = new THREE.Scene(); sceneA.add(filA, relA); sceneB.add(filB, relB);
  const backMat = back.material, slozMat = new THREE.ShaderMaterial({ uniforms: { uA: { value: null }, uB: { value: null }, uC: { value: null }, uDA: { value: null }, uDB: { value: null }, uDC: { value: null }, uVahy: { value: new THREE.Vector3() }, uRes: U.uRes }, vertexShader: BACK_VS.replace(/vRay = [^;]*;/, '').replace('varying vec3 vRay;', ''), fragmentShader: SLOZ_FS, depthTest: true, depthFunc: THREE.AlwaysDepth, depthWrite: true, toneMapped: false });
  const lucMat = new THREE.ShaderMaterial({ uniforms: { ...relA.material.uniforms, uCam: { value: new THREE.Vector3() }, uTx: { value: new THREE.Vector2() }, uViewProj: U.uViewProj, uInvProj: U.uInvProj, uCamWorld: U.uCamWorld }, defines: { KROKY: coarse ? 96 : 160 }, vertexShader: BACK_VS, fragmentShader: MARCH_FS, depthTest: true, depthFunc: THREE.AlwaysDepth, depthWrite: true, toneMapped: false });
  const luc = new THREE.Mesh(back.geometry, lucMat), sceneL = new THREE.Scene(); luc.frustumCulled = false; sceneL.add(luc);
  let rtC = null, mkRt = null, volSig = '', svizny = false, meraj = 0;
  let rtA = null, rtB = null; const bsz = new THREE.Vector2();
  function targets() {
    renderer.getDrawingBufferSize(bsz); const w = Math.max(1, bsz.x), h = Math.max(1, bsz.y);
    if (rtA && rtA.width === w && rtA.height === h) return;
    [rtA, rtB].forEach((r) => { if (r) { r.depthTexture.dispose(); r.dispose(); } });
    const mk = () => { const r = new THREE.WebGLRenderTarget(w, h, { depthBuffer: true }); r.depthTexture = new THREE.DepthTexture(w, h); return r; };
    rtA = mk(); rtB = mk(); if (rtC) { rtC.depthTexture.dispose(); rtC.dispose(); rtC = null; } mkRt = mk; volSig = '';
  }

  /* ---------- stav: stojan P, azimut a, náklon t, výrez (F = strana celého obrazu pohľadu v css px, (uc, vc) = bod obrazu v strede voľnej časti).
     drag = otáčanie ťahom, tilt = náklon ťahom, tr = prechod, ov = natočenie prehľadu pri odchode k miestu (návrat doň). */
  const cut = o.cut || ((f) => f());     // strih s prelínaním (main.js)
  const st = { on: false, P: OVR, k: 0, a: angOf(OVR, 0), t: 0, F: 1000, uc: 0.5, vc: 0.5, fit: 0, all: null, corners: null, tr: null, drag: null, tilt: null, last: null, back: null, size: '', ov: null, seq: 0, go: 0, wait: 0, path: null, want: null };
  const vw = { cw: 1, ch: 1, fr: { x0: 0, y0: 0, x1: 1, y1: 1 } };
  function measure() { vw.cw = canvas.clientWidth || 1; vw.ch = canvas.clientHeight || 1; vw.fr = (o.free && o.free()) || { x0: 0, y0: 0, x1: vw.cw, y1: vw.ch }; }
  const fcx = () => (vw.fr.x0 + vw.fr.x1) / 2, fcy = () => (vw.fr.y0 + vw.fr.y1) / 2;
  const dpr = () => renderer.getPixelRatio();
  const viewNow = () => viewAt(st.P, st.a, st.t);
  function capNow() {                   // záber, ktorý je práve na obraze (pri náklone ten bližší)
    const P = st.P;
    if (st.t > 0 && P.top) return st.t >= 1 || st.t > 0.5 ? P.top : P.caps[nearestK(P, st.a)];
    const n = near2(P, st.a); return P.caps[n.w < 0.5 ? n.a : n.b];
  }
  /* najširší záber prehľadu je len kemp (22. 12. 2026: hosť nepotrebuje vidieť okolie): viditeľná časť plátna sa v každom natočení zmestí do obdĺžnika okolo
     bodov o.crop (hranica kempu, kus susednej budovy a cesta). Širšie sa oddialiť nedá a posun sa zastaví na jeho okraji. */
  function cropOf(v, camp) {            // camp = len kemp, bez príjazdovej cesty (o.way)
    let u0 = 1, u1 = 0, v0 = 1, v1 = 0; const p = new THREE.Vector3(), add = (q, m) => { p.set(q[0], 0, q[1]); const [u, w] = uvOf(v, p); u0 = Math.min(u0, u - m); u1 = Math.max(u1, u + m); v0 = Math.min(v0, w - m); v1 = Math.max(v1, w + m); };
    (o.crop || []).forEach((q) => add(q, 0)); if (WAY && !camp) WAY.forEach((q) => add(q, 0.012));
    if (u1 <= u0) return { u0: 0, u1: 1, v0: 0, v1: 1 };
    return { u0: clamp(u0, 0, 1), u1: clamp(u1, 0, 1), v0: clamp(v0, 0, 1), v1: clamp(v1, 0, 1) };
  }
  const seen = () => (vw.fr.under ? Math.min(vw.ch, vw.fr.y1 + 8) : vw.ch);   // výška plátna, ktorú nekryje list stránky
  /* celý kemp naraz (22. 12. 2026, snímka z iPhonu: M21 aj s cenou skončila pod listom): všetky miesta (o.must) sa zmestia do časti plátna, ktorú list nekryje,
     hore je pás na bublinu s cenou. Vráti stranu obrazu a bod obrazu, ktorý patrí do stredu voľnej časti. */
  const TOPPAD = o.topPad || 34, SIDEPAD = 10, MUST = o.must && o.must.length ? o.must : null, WAY = MUST && o.way && o.way.length ? o.way : null, ROOM = 0.7;
  function uvBox(v, list) { const b = { u0: 1e9, u1: -1e9, v0: 1e9, v1: -1e9 }, p = new THREE.Vector3(); list.forEach((q) => { p.set(q[0], 0, q[1]); const [u, w] = uvOf(v, p); b.u0 = Math.min(b.u0, u); b.u1 = Math.max(b.u1, u); b.v0 = Math.min(b.v0, w); b.v1 = Math.max(b.v1, w); }); return b; }
  const winW = () => (vw.fr.clear ? vw.fr.clear.x1 - vw.fr.clear.x0 : vw.cw) - 2 * SIDEPAD, winH = () => Math.max(60, seen() - TOPPAD - 14), fitF = (b) => Math.min(winW() / Math.max(1e-4, b.u1 - b.u0), winH() / Math.max(1e-4, b.v1 - b.v0));
  function wholeWin(v, F0) {
    const a = uvBox(v, MUST), h = seen(), F = F0 || fitF(a); let uc = (a.u0 + a.u1) / 2, vc = (a.v0 + a.v1) / 2;
    if (WAY) {                          // stred medzi kempom a príjazdovou cestou; miesta pritom ostanú v obraze vždy celé
      const b = uvBox(v, MUST.concat(WAY)), hu = winW() / F / 2, hv = winH() / F / 2;
      uc = clamp((b.u0 + b.u1) / 2, Math.min(uc, a.u1 - hu), Math.max(uc, a.u0 + hu)); vc = clamp((b.v0 + b.v1) / 2, Math.min(vc, a.v1 - hv), Math.max(vc, a.v0 + hv));
    }
    const q = vw.fr.clear; return { F, uc: uc + (fcx() - (q ? (q.x0 + q.x1) / 2 : vw.cw / 2)) / F, vc: vc - (fcy() - (TOPPAD + h - 14) / 2) / F };   // q: voľná plocha vedľa tlačidiel (main.js: api.clearCtl)
  }
  /* najmenší obraz celého kempu: všetky miesta, a ak ju stránka dáva (o.way), aj cesta z hlavnej po recepciu; kvôli nej sa kemp zmenší najviac na 80 % */
  function wholeF(v) {
    const c = cropOf(v, true), cover = Math.max(vw.cw / (c.u1 - c.u0), seen() / (c.v1 - c.v0)); if (!MUST) return cover;
    let F = Math.max(vw.cw, seen(), Math.min(cover, fitF(uvBox(v, MUST)))); if (WAY) F = Math.max(vw.cw, seen(), Math.min(F, Math.max(fitF(uvBox(v, MUST.concat(WAY))), F * ROOM))); return F;
  }
  function limits(v) {                  // najmenšia a najväčšia strana obrazu na plátne
    if (st.P.ov) { const lo = wholeF(v); return [lo, Math.max(lo * 1.4, (v.tres || OV.tres) * 1.6 / Math.min(2, dpr()))]; }
    /* miesto: záber vždy pokryje celú viditeľnú časť plátna, okraj sa nikdy nedopĺňa (22. 12. 2026: roztiahnuté pixely po stranách) */
    const f = st.fit || 1000, b = bare(), lo = Math.max(b.x1 - b.x0, b.y1 - b.y0);
    return [lo, Math.max(lo * 1.6, f * 1.25, Math.min(f * 2.6, 1440 * 2.4 / dpr()))];
  }
  /* viditeľná časť plátna pri mieste: vedľa nepriehľadného panela, alebo nad ním aj s kúskom pod jeho zaoblenými rohmi */
  const bare = () => ({ x0: vw.fr.x0 - 8, y0: vw.fr.y0 - 8, x1: vw.fr.x1 + 8, y1: Math.min(vw.ch, vw.fr.y1 + 32) });
  /* výrez: obraz pokryje celé plátno, ak je dosť veľký; inak aspoň voľnú časť; inak je v jej strede */
  function windowOf(F, uc, vc, view) {
    let x = uc * F - fcx(), y = (1 - vc) * F - fcy();
    if (st.P.ov) {
      const v = view || viewNow(), c = cropOf(v), h = seen(), d = (1 - c.v1) * F, e = (1 - c.v0) * F - h, m = MUST && wholeWin(v, F); let a = c.u0 * F, b = c.u1 * F - vw.cw;
      if (m && vw.fr.clear && b >= a + 1) { const X = clamp(m.uc * F - fcx(), 0, Math.max(0, F - vw.cw)); a = Math.min(a, X); b = Math.max(b, X); }   // celý kemp vedľa tlačidiel smie siahnuť aj za okraj výrezu
      /* kemp je na plátne menší než voľná časť (nízky pás nad listom): v tom smere sa neposúva, miesta sú v strede */
      return { x: b >= a + 1 ? clamp(x, a, b) : clamp(m ? m.uc * F - fcx() : (a + b) / 2, 0, Math.max(0, F - vw.cw)), y: e >= d + 1 ? clamp(y, d, e) : clamp(m ? (1 - m.vc) * F - fcy() : (d + e) / 2, 0, Math.max(0, F - h)) };
    }
    const b = bare(); return { x: clamp(x, -b.x0, Math.max(-b.x0, F - b.x1)), y: clamp(y, -b.y0, Math.max(-b.y0, F - b.y1)) };
  }
  function settle(v) {                  // obmedzenia priblíženia a posunu; (uc, vc) podľa skutočného výrezu
    v = v || viewNow(); const [lo, hi] = limits(v); st.F = clamp(st.F, lo, hi);
    const w = windowOf(st.F, st.uc, st.vc, v); st.uc = (w.x + fcx()) / st.F; st.vc = 1 - (w.y + fcy()) / st.F; return w;
  }
  /* póza kamery: poloha, otočenie, uhol záberu a výrez (z = F / výška plátna; sx, sy = kde je stred plátna v obraze, od jeho stredu) */
  function poseNow(v) {
    v = v || viewNow(); const w = settle(v), c0 = st.P.caps[0];
    return { E: v.E.clone(), Q: v.Q.clone(), tan: v.tan, z: st.F / vw.ch, sx: (w.x + vw.cw / 2) / st.F - 0.5, sy: (w.y + vw.ch / 2) / st.F - 0.5, near: c0.near, far: c0.far };
  }
  function putPose(p) {
    const F = p.z * vw.ch, x = (p.sx + 0.5) * F - vw.cw / 2, y = (p.sy + 0.5) * F - vw.ch / 2;
    camera.position.copy(p.E); camera.quaternion.copy(p.Q); camera.fov = 2 * Math.atan(p.tan) / D2R; camera.aspect = 1; camera.near = p.near; camera.far = p.far;
    camera.setViewOffset(F, F, x, y, vw.cw, vw.ch); camera.updateProjectionMatrix(); camera.updateMatrixWorld(); st.last = p;
  }
  function mixPose(a, b, t) {
    return { E: a.E.clone().lerp(b.E, t), Q: new THREE.Quaternion().slerpQuaternions(a.Q, b.Q, t), tan: lerp(a.tan, b.tan, t), z: Math.exp(lerp(Math.log(a.z), Math.log(b.z), t)),
      sx: lerp(a.sx, b.sx, t), sy: lerp(a.sy, b.sy, t), near: Math.exp(lerp(Math.log(a.near), Math.log(b.near), t)), far: Math.max(a.far, b.far) };
  }
  /* kotva otáčania a náklonu: bod zeme v strede voľnej časti (pri mieste jeho stred) a mierka v px na meter hĺbky */
  const depthOf = (v, G) => Math.max(0.5, (G.x - v.E.x) * v.f.x + (G.y - v.E.y) * v.f.y + (G.z - v.E.z) * v.f.z);
  function groundAt(v, px, py) {
    const w = windowOf(st.F, st.uc, st.vc), x = (w.x + px) / st.F * 2 - 1, y = (1 - (w.y + py) / st.F) * 2 - 1;
    const d = v.f.clone().addScaledVector(v.r, x * v.tan).addScaledVector(v.u, y * v.tan);
    return d.y < -0.02 ? v.E.clone().addScaledVector(d, -v.E.y / d.y) : null;
  }
  function anchor() {
    measure(); const v = viewNow(); settle(v);
    const G = st.P.ov ? groundAt(v, fcx(), fcy()) || st.P.c.clone() : st.P.c.clone();
    return { G, ppm: st.F / (2 * v.tan * depthOf(v, G)), whole: st.P.ov && !!MUST && st.whole };
  }
  function follow(v, A) {
    if (A.whole) { st.F = wholeF(v); const w = wholeWin(v, st.F); st.uc = w.uc; st.vc = w.vc; settle(v); return; }   // na obraze je celý kemp: v obraze ostane celý aj počas otáčania a náklonu
    const [u, q] = uvOf(v, A.G); st.F = A.ppm * 2 * v.tan * depthOf(v, A.G); st.uc = u; st.vc = q; settle(v);
  }
  function poseAt(a, t, A) {            // póza pri azimute a a náklone t s kotvou A (stav sa nemení)
    const keep = { a: st.a, t: st.t, F: st.F, uc: st.uc, vc: st.vc }; st.a = a; st.t = t;
    const v = viewNow(); follow(v, A); const p = poseNow(v); Object.assign(st, keep); return p;
  }
  /* čo je práve na obraze (aj uprostred prechodu): z toho začína ďalší prechod */
  function current() {
    const T = st.tr;
    if (T) {
      const t = clamp((performance.now() - T.t0) / T.dur, 0, 1), m = T.flat ? 0 : T.mix(t); let cap = (m < 0.5 ? T.ca : T.cb) || T.ca || OV;
      if (T.aAt && !T.flat) { const n = near2(st.P, T.aAt(T.lin ? t : ease(t))); cap = st.P.caps[n.w < 0.5 ? n.a : n.b]; }
      return { pose: st.last || poseNow(), cap, s: best(cap.name) };
    }
    measure(); const cap = capNow(); return { pose: poseNow(), cap, s: best(cap.name) };
  }
  /* prelet medzi prehľadom a miestom: vzdialenosť od miesta sa mení geometricky (miesto rastie rovnomerne, nie až na konci), smer sa otáča po guli */
  function zoomArc(C, A, B) {
    const a = A.clone().sub(C), b = B.clone().sub(C), da = a.length(), db = b.length(); a.normalize(); b.normalize();
    const q = new THREE.Quaternion().setFromUnitVectors(a, b);
    return (t) => a.clone().applyQuaternion(new THREE.Quaternion().slerp(q, t)).multiplyScalar(Math.exp(lerp(Math.log(da), Math.log(db), t))).add(C);
  }
  function run(T) { T.t0 = performance.now(); st.tr = T; }
  /* zastaví dobeh otáčania tam, kde práve je: ďalší ťah alebo klik pokračuje odtiaľ (predtým sa počas dobehu stratil) */
  function halt() {
    const T = st.tr; if (!T || !T.aAt) return null;
    const t = clamp((performance.now() - T.t0) / T.dur, 0, 1);
    st.tr = null; st.a = T.aAt(T.lin ? t : ease(t)); if (T.tAt) st.t = T.tAt(T.lin ? t : ease(t)); measure(); follow(viewNow(), T.A); return T;
  }

  /* ---------- vykreslenie (main.js ho volá pred renderer.render) */
  function frame(now) {
    dayTick(now); measure();
    const P = st.P;
    if (!P.ov && st.fit) {                // iná veľkosť plátna alebo voľnej časti: miesto sa znova zmestí
      const sig = Math.round(vw.fr.x1 - vw.fr.x0) + 'x' + Math.round(vw.fr.y1 - vw.fr.y0);
      if (sig !== st.size) { const f0 = st.fit; st.size = sig; st.fit = placeFit(P, st.corners); if (f0) st.F = st.zoomed ? st.F * st.fit / f0 : st.fit; }   // po zavretí klávesnice sa miesto vráti presne tam, kde bolo
      else if (!st.tr) st.zoomed = st.F > Math.max(st.fit, limits(viewNow())[0]) * 1.02;
    }
    /* celý kemp na obraze a zmenila sa voľná časť (list sa stiahol alebo narástol, telefón sa otočil): mapa sa sama prispôsobí, aby boli vždy vidieť všetky miesta */
    if (P.ov && MUST && st.whole && !st.drag && !st.tilt && !st.wait) {
      const sig = wsig();
      if (sig !== st.wsize && !(st.tr && !st.tr.goal)) { const was = +String(st.wsize || '').split('x')[1] || 0, near = !was || Math.abs(was - seen()) < 60; st.wsize = sig; const v = viewNow(), f = wholeWin(v, limits(v)[0]); winTo(f.F, f.uc, f.vc, near, 320); }   // malý posun (list pod prstom) hneď, veľký plynulo
    }
    if (!zahriate && !P.ov && !st.tr && !st.wait) zahrej();
    if (!st.tr && !st.drag && !st.tilt && between() && (!st.wait || now > late)) land();   // obraz v pokoji medzi zábermi: dobehne na najbližší presný
    const T = st.tr;
    if (T) {
      const t = calm.matches ? 1 : clamp((now - T.t0) / T.dur, 0, 1), e = T.lin ? t : ease(t);
      putPose(T.pose ? T.pose(e) : mixPose(T.a, T.b, e));
      if (T.draw) T.draw(e);
      else if (T.flat) { if (T.sa) single(T.ca, T.sa); else drawPair(T.ca, T.sa, null, null, 0); }
      else drawPair(T.ca, T.sa, T.cb, T.sb, T.mix(t));
      if (t >= 1) { st.tr = null; if (T.done) T.done(); }
      return;
    }
    putPose(poseNow());
    st.ostri = false; const cisty = (cap) => { const s = best(cap.name); if (!have(cap.name)) { st.ostri = true; get(cap.name).catch(() => {}); } if (s) single(cap, s); return !!s; };   // obraz v pokoji je vždy skutočný záber; kým sa ostrý sťahuje, stojí jeho malá verzia
    if (st.t >= 1 && P.top) { if (cisty(P.top)) return; }
    else if (!P.ov && (st.t > 0 ? !!P.top : onCap(P, st.a) == null)) { const g = st.drag || st.tilt; drawMid(P, st.a, st.t, !(g && now - g.tm > 180) || (coarse && !!dayT)); return; }   // miesto sa otáča medzi zábermi; keď prst zastane, obraz sa zloží presne
    else if (st.t > 0 && P.top) {        // náklon: záber na kruhu a záber zhora z kamery na oblúku medzi nimi
      const ca = P.caps[nearestK(P, st.tilt ? st.tilt.aRing : st.a)];
      drawPair(ca, best(ca.name), P.top, best(P.top.name), smooth(0.15, 0.85, st.t)); return;
    } else {                             // na kruhu: presný záber, medzi zábermi dva najbližšie
      const n = near2(P, st.a);
      if (n.w === 0) { if (cisty(P.caps[n.a])) return; }
      else { drawPair(P.caps[n.a], best(P.caps[n.a].name), P.caps[n.b], best(P.caps[n.b].name), n.w); return; }
    }
    drawPair(OV, have(OV.name), null, null, 0);
  }
  function single(cap, s) {
    back.material = backMat;
    U.uMode.value = 0; U.uCol.value = s.col; U.uHgt.value = s.hgt || (have(OV.name) || {}).hgt; U.uE.value.copy(cap.E); U.uR.value.copy(cap.r); U.uU.value.copy(cap.u); U.uF.value.copy(cap.f); U.uTan.value = cap.tan;
    let tiles = 0, list = [];
    if (cap.tiles && cap.tiles.length && camera.view && camera.view.fullHeight * dpr() > cap.res * 0.9) {   // priblížený prehľad: ostré diely, kde sú už načítané
      const want = visibleTiles(cap); want.forEach((t) => { if (!have(t.name)) get(t.name, false); });
      list = want.filter((t) => have(t.name)).slice(0, 4);
    }
    for (let i = 0; i < 4; i++) {
      const r = U['uTR' + i].value, t = list[i];
      if (t) { U['uT' + i].value = have(t.name).col; r.set(t.rect[0], t.rect[1], t.rect[2], t.rect[3]); tiles = 1; } else r.set(-1, 0, 0, 0);
    }
    U.uTiles.value = tiles; sync();
  }
  const NDC = [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 0], [0, -1], [0, 1], [-1, 0], [1, 0]];
  function visibleTiles(cap) {           // diely, ktoré zasahujú do plátna (aj pri pootočenom pohľade zhora), najväčší presah prvý
    let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; const p = new THREE.Vector3();
    NDC.forEach(([x, y]) => { p.set(x, y, 0.5).unproject(camera); const [u, v] = uvOf(cap, p); u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); });
    return cap.tiles.map((t) => ({ t, o: Math.max(0, Math.min(u1, t.rect[2]) - Math.max(u0, t.rect[0])) * Math.max(0, Math.min(v1, t.rect[3]) - Math.max(v0, t.rect[1])) }))
      .filter((x) => x.o > 0).sort((a, b) => b.o - a.o).map((x) => x.t);
  }
  function sync() {
    U.uInvProj.value.copy(camera.projectionMatrixInverse); U.uCamWorld.value.copy(camera.matrixWorld);
    U.uViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    renderer.getDrawingBufferSize(bsz); U.uRes.value.copy(bsz);
  }
  /* pohľad na miesto z ľubovoľného uhla: susedné smery a pri náklone aj záber zhora, každý s váhou podľa toho, ako blízko je. V pohybe stačí reliéf z mriežky
     (na rýchlej karte aj tu presné skladanie), stojaci obraz sa počíta raz a potom sa len ukazuje */
  let zahriate = false;
  function zahrej() {                    // shadery pre stojaci obraz sa preložia dopredu, hneď ako miesto stojí: prvé pustenie ťahu by inak na telefóne škublo
    if (zahriate) return; zahriate = true; targets(); const rt0 = renderer.getRenderTarget(), m = new THREE.Mesh(back.geometry, slozMat), s = new THREE.Scene(); m.frustumCulled = false; s.add(m);
    renderer.setRenderTarget(rtA); renderer.compileAsync(sceneL, camera).catch(() => {}); renderer.setRenderTarget(rt0); renderer.compileAsync(s, camera).catch(() => {});
  }
  function drawMid(P, a, t, hyb) {
    const n = near2(P, a), all = [[P.caps[n.a], (1 - n.w) * (1 - t)], [P.caps[n.b], n.w * (1 - t)], [P.top, t]].filter((q) => q[0] && q[1] > 0.002), L = [];
    all.forEach(([cap, w]) => { const s = best(cap.name); if (s && s.hgt) L.push([cap, s, w]); else rych(cap.name).catch(() => {}); });
    if (!L.length) { const c = all[0][0]; drawPair(c, null, null, null, 0); return; }
    if (hyb && !svizny) {
      const c = t > 0 && P.top ? P.caps[n.w < 0.5 ? n.a : n.b] : P.caps[n.a], d = t > 0 && P.top ? P.top : n.w ? P.caps[n.b] : null, w = t > 0 ? smooth(0.15, 0.85, t) : n.w;
      drawPair(c, best(c.name), d, d && best(d.name), w); return;
    }
    targets(); sync(); if (L.length > 2 && !rtC) rtC = mkRt();
    const sig = [rtA.width, rtA.height, ...camera.matrixWorld.elements, ...camera.projectionMatrix.elements, SU.uSun.value, SU.uSMix.value, SU.uSA.value && SU.uSA.value.id, SU.uSB.value && SU.uSB.value.id, ...SU.uSkyT.value.toArray(), ...SU.uAll.value.toArray(), ...L.map((q) => q[1].col.id)].join(), v = slozMat.uniforms, RT = [rtA, rtB, rtC];
    if (sig !== volSig) {
      const cc = renderer.getClearColor(new THREE.Color()), ca0 = renderer.getClearAlpha(), rt0 = renderer.getRenderTarget(), u = lucMat.uniforms, t0 = performance.now();
      L.forEach(([cap, s], i) => { setCap(u, cap, s); u.uCam.value.copy(camera.position); u.uTx.value.set(1 / s.hgt.image.width, 1 / s.hgt.image.height); renderer.setRenderTarget(RT[i]); renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false); renderer.render(sceneL, camera); });
      if (meraj < 4 || !hyb) { renderer.readRenderTargetPixels(RT[L.length - 1], 0, 0, 1, 1, new Uint8Array(4)); if (meraj++ > 0) svizny = !coarse && (performance.now() - t0) / L.length < 5; }   // prvé meranie je preklad shadera
      renderer.setRenderTarget(rt0); renderer.setClearColor(cc, ca0); volSig = sig;
    }
    ['A', 'B', 'C'].forEach((k, i) => { const r = L[i] ? RT[i] : RT[0]; v['u' + k].value = r.texture; v['uD' + k].value = r.depthTexture; });
    v.uVahy.value.set(L[0][2], L[1] ? L[1][2] : 0, L[2] ? L[2][2] : 0); back.material = slozMat;
  }
  function drawPair(ca, sa, cb, sb, w) {   // dva zábery ako reliéf do vlastných obrazov, potom ich zloženie
    targets(); volSig = ''; back.material = backMat;
    const one = (rt, cap, s, rel) => {
      renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 0); renderer.clear(true, true, false);
      rel.visible = rel.fill.visible = !!(s && s.hgt); if (rel.visible) { const u = rel.material.uniforms; setCap(u, cap, s); u.uPx.value.set(rt.width / 2 / dpr(), rt.height / 2 / dpr()); }
      renderer.render(rel.parent, camera);
    };
    const cc = renderer.getClearColor(new THREE.Color()), ca0 = renderer.getClearAlpha(), rt0 = renderer.getRenderTarget();
    const A = sa ? [ca, sa] : cb && sb ? [cb, sb] : [OV, have(OV.name)], B = sa && cb && sb ? [cb, sb] : A;
    one(rtA, A[0], A[1], relA); if (B !== A) one(rtB, B[0], B[1], relB);
    renderer.setRenderTarget(rt0); renderer.setClearColor(cc, ca0);
    U.uMode.value = 1; U.uA.value = rtA.texture; U.uB.value = (B !== A ? rtB : rtA).texture; U.uDA.value = rtA.depthTexture; U.uDB.value = (B !== A ? rtB : rtA).depthTexture; U.uMix.value = B !== A ? w : 0; sync();
  }
  function near2(P, a) {                 // vyrenderované zábery na kruhu tesne pred a za uhlom a a váha druhého
    const hv = P.ring, k0 = onCap(P, a); if (hv.length === 1) return { a: hv[0], b: hv[0], w: 0 };
    if (k0 != null) return { a: k0, b: k0, w: 0 };
    let ia = 0, fa = 1e9, ib = 0, fb = 1e9;
    hv.forEach((k, i) => { const f = fwd(a - angOf(P, k)), g = fwd(angOf(P, k) - a); if (f < fa) { fa = f; ia = i; } if (g > 0 && g < fb) { fb = g; ib = i; } });
    return { a: hv[ia], b: hv[ib], w: fa / (fa + fb) };
  }

  /* ---------- prehľad: výrez, ktorý ukáže dané body vo voľnej časti plátna */
  function fitPoints(cap, pts, pad) {
    let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9; const p = new THREE.Vector3();
    pts.forEach((q) => { p.set(q[0], q[2] || 0, q[1]); const [u, v] = uvOf(cap, p); u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); });
    const fw = Math.max(40, vw.fr.x1 - vw.fr.x0 - 2 * pad), fh = Math.max(40, vw.fr.y1 - vw.fr.y0 - 2 * pad);
    return { F: Math.min(fw / Math.max(1e-4, u1 - u0), fh / Math.max(1e-4, v1 - v0)), uc: (u0 + u1) / 2, vc: (v0 + v1) / 2 };
  }
  const wsig = () => Math.round(vw.cw) + 'x' + Math.round(seen()) + (vw.fr.clear ? 'x' + Math.round(vw.fr.clear.x1) : '');   // podľa čoho sa pozná, že sa celý kemp treba zarovnať znova
  function winTo(F, uc, vc, jump, dur, done) {   // posun a priblíženie toho istého pohľadu (kamera stojí, obraz je stále presný)
    if (jump || calm.matches) { st.tr = null; st.F = F; st.uc = uc; st.vc = vc; settle(); if (done) done(); return; }
    const cur = current(), keep = { F: st.F, uc: st.uc, vc: st.vc }; st.F = F; st.uc = uc; st.vc = vc; const b = poseNow(), end = { F: st.F, uc: st.uc, vc: st.vc }; Object.assign(st, keep);
    const c = capNow(); run({ dur, flat: true, goal: end, a: cur.pose, b, ca: c, sa: best(c.name), done: () => { Object.assign(st, end); if (done) done(); } });
  }
  function corners(P, list) {            // rohy miesta a výška vecí na ňom
    const pts = list || [[P.c.x - 5, P.c.z - 5], [P.c.x + 5, P.c.z - 5], [P.c.x + 5, P.c.z + 5], [P.c.x - 5, P.c.z + 5]];
    return pts.flatMap((q) => [new THREE.Vector3(q[0], 0, q[1]), new THREE.Vector3(q[0], 2.6, q[1])]);
  }
  function extent(cap, pts) {            // šírka a výška miesta v zábere, súmerne okolo stredu záberu (stred miesta ostáva v strede voľnej časti)
    let du = 0, dv = 0; pts.forEach((p) => { const [u, v] = uvOf(cap, p); du = Math.max(du, Math.abs(u - 0.5)); dv = Math.max(dv, Math.abs(v - 0.5)); }); return [du * 2, dv * 2];
  }
  function placeFit(P, list) {           // strana obrazu, pri ktorej sa miesto s kótami zmestí do voľnej časti vo všetkých pohľadoch (zhora pri každom natočení)
    const pts = corners(P, list), fw = Math.max(60, vw.fr.x1 - vw.fr.x0 - 24), fh = Math.max(60, vw.fr.y1 - vw.fr.y0 - 24);
    const fits = P.ring.map((k) => { const [w, h] = extent(P.caps[k], pts); return Math.min(fw / w, fh / h); });
    if (P.top) { let r = 0; pts.forEach((p) => { const [u, v] = uvOf(P.top, p); r = Math.max(r, Math.hypot(u - 0.5, v - 0.5)); }); fits.push(Math.min(fw, fh) / Math.max(1e-4, 2 * r)); }
    return Math.min(...fits);
  }
  function bestK(P, list) {              // prvý pohľad: miesto čo najväčšie vo voľnej časti, pri podobnom skôr z juhu (odkiaľ je prehľad)
    const pts = corners(P, list), fw = Math.max(60, vw.fr.x1 - vw.fr.x0), fh = Math.max(60, vw.fr.y1 - vw.fr.y0);
    let best = P.ring[0], bs = -1;
    P.ring.forEach((k) => { const [w, h] = extent(P.caps[k], pts), s = Math.min(fw / w, fh / h) * (1 + 0.12 * Math.cos((angOf(P, k) - 180) * D2R)); if (s > bs) { bs = s; best = k; } });
    return best;
  }
  function nearestK(P, a) { let best = P.ring[0], bd = 1e9; P.ring.forEach((k) => { const d = Math.abs(wrap(a - angOf(P, k))); if (d < bd) { bd = d; best = k; } }); return best; }
  function dookola(P) { return MALE ? Promise.allSettled(P.ring.map((q) => P.caps[q]).concat(P.top || []).map((c) => (have(c.name) ? null : get(maly(c.name))))) : Promise.resolve(); }   // malé verzie všetkých smerov
  const naZaber = (a) => a + wrap(angOf(st.P, nearestK(st.P, a)) - a);   // azimut najbližšieho skutočného záberu, bez otočky dookola
  function preload(P, k) {               // najprv malé zábery dookola (otáčanie potom na nič nečaká), potom ostrý na obraze, susedné a zhora; druhí susedia až po nich
    const i = P.ring.indexOf(k), n = P.ring.length, near = (ds) => ds.filter((d) => i >= 0 && n > Math.abs(d)).map((d) => dopredu(P.caps[P.ring[(i + d + n * 4) % n]].name)), tu = () => st.P === P && !st.tr && !st.drag && nearestK(P, st.a) === k;
    dookola(P).then(() => get((st.t >= 1 && P.top ? P.top : P.caps[k]).name)).then(() => {
      if (!tu()) return; const first = near([1, -1]); if (P.top) first.push(dopredu(P.top.name));
      if (!(coarse && P.ov)) Promise.allSettled(first).then(() => { if (tu()) near([2, -2]); });   // prehľad na telefóne nie: záber má ~22 MB
    }).catch(() => {});
  }
  function inUse(name) {                 // textúra, ktorá sa práve kreslí alebo hneď bude (nesmie sa uvoľniť)
    if (name[0] === '~') name = name.slice(1);
    const T = st.tr; if (T && ((T.ca && T.ca.name === name) || (T.cb && T.cb.name === name) || (T.ks && T.ks.some((k) => st.P.caps[k].name === name)))) return true;
    if (st.path && st.path.includes(name)) return true;
    const P = st.P, n = near2(P, st.a); if (P.caps[n.a].name === name || P.caps[n.b].name === name || (P.top && P.top.name === name) || name === OV.name) return true;
    const o = st.ov; return !!(o && (OVR.caps[nearestK(OVR, o.a)].name === name || (OVR.top && OVR.top.name === name)));
  }
  function ringPath(P, a0, a1) {          // zábery na kruhu, ktoré otáčanie z a0 do a1 použije
    const ks = new Set(), lo = Math.min(a0, a1), hi = Math.max(a0, a1);
    for (let a = lo; ; a += 15) { const n = near2(P, Math.min(a, hi)); ks.add(n.a); ks.add(n.b); if (a >= hi) break; }
    return [...ks];
  }
  /* obraz nesmie ostať stáť medzi zábermi (iPhone 20. 12. 2026: náklon v izbe parcely ostal v polovici a koruny boli rozťahané do zvislých pásov).
     Dobeh po pustení prsta čakal na stiahnutie záberov: pri pomalej sieti stál reliéf na obraze celé sekundy, pri zlyhanom sťahovaní natrvalo.
     Preto najviac WAIT ms, potom obraz dobehne na najbližší záber, ktorý už je v pamäti; chýbajúci sa sťahuje ďalej a je pripravený na ďalší ťah. */
  const WAIT = 350; let late = 0, retry = 0;
  const between = () => (st.t > 0 ? st.t < 1 : onCap(st.P, st.a) == null);
  function land() {
    const P = st.P, a0 = st.a, t0 = st.t; let k = null, bd = 1e9;
    P.ring.forEach((q) => { const d = Math.abs(wrap(a0 - angOf(P, q))); if (d < bd && best(P.caps[q].name)) { bd = d; k = q; } });
    const up = t0 > 0 && !!P.top && !!best(P.top.name) && (k == null || t0 > 0.5);
    if (k == null && !up) { if (performance.now() > retry) { retry = performance.now() + 1500; rych(P.caps[nearestK(P, a0)].name).catch(() => {}); } return; }   // v pamäti nie je žiadny: skúša sa sťahovať ďalej
    const A = anchor(); st.seq++; st.wait = 0;
    if (!(t0 > 0)) { spinRun(k, a0 + wrap(angOf(P, k) - a0), A); return; }
    const t1 = up ? 1 : 0, q = k == null ? nearestK(P, a0) : k, a1 = up ? a0 : angOf(P, q), aAt = (t) => (up ? a0 : a1 + wrap(a0 - a1) * t / t0), c = P.caps[q];
    run({ dur: clamp(Math.abs(t1 - t0) * 800, 260, 800), ca: c, sa: best(c.name), cb: P.top, sb: P.top && best(P.top.name),
      pose: (e) => { const t = lerp(t0, t1, e); return poseAt(aAt(t), t, A); }, mix: (t) => smooth(0.15, 0.85, lerp(t0, t1, ease(t))),
      done: () => { st.t = t1; st.a = a1; st.k = q; follow(viewNow(), A); if (!t1) preload(P, q); } });
  }
  function spinTo(k, dir, A) {           // dobeh otáčania po kruhu na záber k; obraz sa skladá podľa uhla ako pri ťahu, takže sa dá kedykoľvek prerušiť
    /* dir vynúti smer okolo kruhu; cieľ v mieste, kde obraz stojí (klik späť hneď po prvom), ostane na mieste, nie otočenie dookola */
    const P = st.P, a0 = st.a; let a1 = a0 + wrap(angOf(P, k) - a0); if (dir > 0 && a1 < a0 - 1e-3) a1 += 360; if (dir < 0 && a1 > a0 + 1e-3) a1 -= 360;
    A = A || anchor(); const ks = ringPath(P, a0, a1), my = ++st.seq;
    st.path = ks.map((q) => P.caps[q].name); st.wait = my; st.want = { my, P, k, A, a1 }; const end = () => { if (st.wait === my) st.wait = 0; };
    late = performance.now() + WAIT; ciel(P.caps[k]);
    return Promise.all(ks.map((q) => rych(P.caps[q].name))).then(() => {
      end(); if (my !== st.seq || st.P !== P || st.t > 0 || st.drag || st.tilt) return;
      spinRun(k, a1, A);
    }, end);
  }
  function spinRun(k, a1, A) {           // samotný dobeh po kruhu; záber po ceste, ktorý ešte nie je v pamäti, zastúpi jeho sused
    const P = st.P, a0 = st.a, n0 = near2(P, a0), ca = P.caps[n0.w < 0.5 ? n0.a : n0.b], ks = ringPath(P, a0, a1); measure(); st.k = k;
    const aAt = (e) => lerp(a0, a1, e), pair = (q) => [P.caps[q], best(P.caps[q].name)];
    run({ dur: clamp(Math.abs(a1 - a0) * 10, 240, 760), k, A, a1, ks, aAt, ca, sa: best(ca.name), cb: P.caps[k], sb: best(P.caps[k].name),
      pose: (e) => poseAt(aAt(e), 0, A), mix: (t) => smooth(0.1, 0.9, t),
      draw: (e) => { const n = near2(P, aAt(e)); drawPair(...pair(n.a), ...(n.w ? pair(n.b) : [null, null]), n.w); },
      done: () => { st.a = angOf(P, k); follow(P.caps[k], A); preload(P, k); } });
  }
  /* miesto: pohyb na ľubovoľný uhol a1 a náklon t1; dobeh po ťahu (v = stupne za sekundu) nadviaže na rýchlosť prsta. Chýbajúce zábery sa počkajú najviac WAIT ms */
  function glide(a1, t1, A, v) {
    const P = st.P, a0 = st.a, t0 = st.t; A = A || anchor(); if (t0 >= 1 && t1 >= 1) { rollTo(a1, A); return Promise.resolve(true); }
    const ks = ringPath(P, a0, a1), my = ++st.seq, cs = ks.map((k) => P.caps[k]).concat(Math.max(t0, t1) > 0 && P.top ? [P.top] : []), chyba = cs.filter((c) => !best(c.name)), pohyb = Math.max(Math.abs(a1 - a0) * 11, Math.abs(t1 - t0) * 800);
    st.path = cs.map((c) => c.name); st.k = nearestK(P, a1); ciel(t1 >= 1 && P.top ? P.top : P.caps[st.k]);
    const ide = () => {
      if (st.wait === my) st.wait = 0; if (my !== st.seq || st.P !== P || st.drag || st.tilt) return false; measure();
      const o3 = (e) => 1 - Math.pow(1 - e, 3), q = v ? o3 : (e) => e, aAt = (e) => lerp(a0, a1, q(e)), tAt = (e) => lerp(t0, t1, q(e)), c0 = P.caps[nearestK(P, a0)];
      run({ dur: v ? clamp(3000 * Math.abs(a1 - a0) / Math.max(1, Math.abs(v)), 200, 900) : clamp(pohyb, 320, 900), lin: !!v, k: st.k, A, a1, t1, ks, aAt, tAt, ca: c0, sa: best(c0.name), cb: P.top, sb: P.top && best(P.top.name), mix: (t) => tAt(t),
        pose: (e) => poseAt(aAt(e), tAt(e), A), draw: (e) => { const t = tAt(e), s = t >= 1 && best(P.top.name); if (s) single(P.top, s); else drawMid(P, aAt(e), t, true); },
        done: () => { st.a = a1; st.t = t1; follow(viewNow(), A); preload(P, nearestK(P, a1)); } });
      return true;
    };
    if (!chyba.length) return Promise.resolve(ide());
    st.wait = my; st.want = { my, P, k: st.k, A, a1, t1 }; late = performance.now() + WAIT;
    return Promise.race([Promise.all(chyba.map((c) => rych(c.name))), new Promise((r) => setTimeout(r, 1200))]).then(ide, ide);
  }
  function rollTo(a1, A) {               // zhora: pootočenie obrazu (presné, kamera stojí v oku záberu)
    const P = st.P, a0 = st.a; A = A || anchor(); const c = P.top, aAt = (e) => lerp(a0, a1, e); st.seq++;
    run({ dur: clamp(Math.abs(a1 - a0) * 8, 200, 600), flat: true, A, a1, aAt, ca: c, sa: best(c.name), pose: (e) => poseAt(aAt(e), 1, A), done: () => { st.a = a1; follow(viewNow(), A); } });
  }
  function tiltGo(t1) {                  // dobeh náklonu na kruh (0) alebo zhora (1); zhora nadol sa natočenie stočí k najbližšiemu záberu na kruhu
    const P = st.P; if (!P.top) return Promise.resolve(false);
    const g = st.tilt || { aTop: st.a, aRing: st.t >= 1 ? angOf(P, nearestK(P, st.a)) : st.a, A: anchor() }; st.tilt = null;
    const t0 = st.t, k = nearestK(P, g.aRing), ca = P.caps[k], aAt = (t) => lerpA(g.aRing, g.aTop, t), my = ++st.seq;
    st.wait = my; st.want = { my, P, tilt: true }; late = performance.now() + WAIT; const end = () => { if (st.wait === my) st.wait = 0; return false; };
    ciel(t1 >= 1 ? P.top : ca); return Promise.all([rych(ca.name), rych(P.top.name)]).then(() => {
      end(); if (my !== st.seq || st.P !== P || st.drag || st.tilt) return false;
      measure(); st.t = t0;
      run({ dur: clamp(Math.abs(t1 - t0) * 800, 260, 800), ca, sa: best(ca.name), cb: P.top, sb: best(P.top.name),
        pose: (e) => { const t = lerp(t0, t1, e); return poseAt(aAt(t), t, g.A); }, mix: (t) => smooth(0.15, 0.85, lerp(t0, t1, ease(t))),
        done: () => { st.t = t1; st.a = aAt(t1); st.k = k; follow(viewNow(), g.A); if (!t1) preload(P, k); } });
      return true;
    }, end);
  }

  /* miesto: iný smer aj pohľad zhora je iný záber. Vymení sa strihom s prelínaním; keby sa medzi zábermi skladal obraz ako v prehľade,
     po stranách by chýbal a doplnil by ho roztiahnutý okraj. */
  function swap(k, t) {
    const P = st.P, c = t ? P.top : P.caps[k], my = ++st.seq, end = () => { if (st.wait === my) st.wait = 0; return false; }; st.wait = my; st.want = { my, P, k };
    return brzo(c.name).then(() => {
      end(); if (my !== st.seq || st.P !== P) return false;
      cut(() => { st.tr = null; st.t = t; st.k = k; st.a = angOf(P, k); measure(); settle(); }); if (!t) preload(P, k); return true;
    }, end);
  }

  /* ---------- rozhranie pre main.js */
  const api = {
    base: BASE, get on() { return st.on; }, get kind() { return st.P.ov ? 'o' : 'p'; }, get place() { return st.P.ov ? null : st.P.id; }, get moving() { return !!st.tr || !!st.drag || !!st.tilt || !!st.wait; },
    get top() { return st.t >= 1; },                       // pohľad zhora
    get canTilt() { return !!st.P.top; },                  // je záber zhora
    get canTurn() { return st.t >= 1 ? !!st.P.top : st.P.ring.length > 1; },
    mesh: back, PL, has: (id) => !!PL[id],
    /* nastavenie času: hodiny, pre ktoré sú mapy tieňov (8.5 = 8:30), podiel tieňa na mieste v % a prepnutie */
    hours: TI ? TI.hodiny.map((q) => Math.floor(q / 100) + (q % 100) / 60) : [], setDay, sunUniforms: SU, sunGLSL: SUN_GL,
    shadeOf(id, h) { const i = TI ? api.hours.indexOf(h) : -1, p = i >= 0 && TI.podiel && TI.podiel[id]; return p ? p[i] : null; },
    /* načíta prehľad (výšky aj do pamäte procesora); false = sieť zlyhala, dá sa to skúsiť znova; null = fotky sa v tomto prehliadači použiť nedajú
       (stránka otvorená z disku: obraz sa nedá prečítať), prehliadka ostane živá */
    start() {
      return get(OV.name).then(() => {
        /* obraz stiahnutý cez fetch sa prečítať dá, výšky do pamäte procesora sa preto pripravia až vo voľnej chvíli */
        const bm = have(OV.name).hgt.flipY === false; if (bm) (window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(() => { if (have(OV.name)) cpuOf(OV); }, { timeout: 8000 });
        try { if (!bm && !cpuOf(OV)) throw new Error('výšky prehľadu'); } catch (e) { console.warn('fotky kempu:', e && e.message); return null; }
        st.on = true; back.visible = true; setTimeout(() => (window.requestIdleCallback || ((f) => setTimeout(f, 600)))(() => { if (st.on) dookola(OVR); }, { timeout: 6000 }), 900); return true;
      }, (e) => { console.warn('fotky kempu: záber prehľadu sa nenačítal', (e && e.message) || ''); return false; });
    },
    get waiting() { return !!st.wait || (!!st.ostri && !st.tr && !st.drag && !st.tilt); },   // čaká sa na sťahovanie záberu alebo na jeho ostrú verziu
    /* susedné smery a záber zhora sa sťahujú až pri prvom dotyku plátna (prvé načítanie stránky ostáva ľahké) */
    warm() { if (st.on && !st.warm) { st.warm = true; preload(st.P, onCap(st.P, st.a) != null ? onCap(st.P, st.a) : nearestK(st.P, st.a)); } },
    show(on) { back.visible = !!on && st.on; if (!on) { st.tr = null; st.drag = null; st.tilt = null; } },
    frame,
    /* prehľad: body [x, z, (výška)] sa zmestia do voľnej časti plátna; all = body celého kempu (dolná hranica oddialenia) */
    frameOverview(pts, opt = {}) {
      st.go++; measure(); st.all = opt.all || pts;
      if (!st.P.ov) { api.toOverview(pts, opt); return; }
      const whole = opt.wide && MUST, f = whole ? wholeWin(viewNow(), limits(viewNow())[0]) : fitPoints(viewNow(), pts, opt.pad != null ? opt.pad : 14);
      let F = opt.wide ? 0 : f.F * (opt.zoom || 1); if (opt.atLeast) F = Math.max(F, st.F);
      st.whole = !!whole; st.wsize = wsig(); winTo(F, f.uc, f.vc, !!opt.jump, opt.dur || 700);
    },
    /* posun prehľadu tak, aby bod (x, z) bol v strede voľnej časti; priblíženie ostáva */
    /* vybrané miesto c s rohmi pts: keď ho vo výreze (aj v tom, ku ktorému sa mapa práve hýbe) nie je celé vidieť s bublinou nad ním, mapa sa k nemu posunie; priblíženie ostáva */
    reach(c, pts, jump, no) {              // no = [x0, y0, x1, y1] prepínača stránky nad plátnom, pod ktorým miesto nesmie skončiť
      if (!st.on || !st.P.ov) return; measure(); const g = (st.tr && st.tr.goal) || st, v = viewNow(), uv = (q) => uvOf(v, new THREE.Vector3(q[0], 0, q[1]));
      const fine = (F, uc, vc) => {
        const w = windowOf(F, uc, vc, v), at = (q) => { const [u, z] = uv(q); return [u * F - w.x, (1 - z) * F - w.y]; }, m = at(c), p = pts.map(at);
        if (!(m[1] > (vw.fr.under ? 46 : 56) && p.every(([x, y]) => x > 0 && x < vw.cw && y < vw.fr.y1 + 4))) return false; if (!no) return true;
        const lim = (i, r) => [Math.max(m[i] - r, Math.min(...p.map((q) => q[i]))), Math.min(m[i] + r, Math.max(...p.map((q) => q[i])))], X = lim(0, 44), Y = lim(1, 30);   // veľká plocha: stačí jej stred
        return !(X[0] < no[2] && X[1] > no[0] && Y[0] < no[3] && Y[1] > no[1]);
      };
      if (fine(g.F, g.uc, g.vc)) return;
      const [u, z] = uv(c), hi = limits(v)[1], F = [1, 1.25, 1.55, 1.9].map((q) => Math.min(hi, g.F * q)).find((q) => fine(q, u, z)) || g.F;   // na okraji kempu sa posunúť nedá, mapa sa preto trochu priblíži
      st.whole = false; winTo(F, u, z, jump, 450);
    },
    panOverview(x, z, jump) { if (!st.P.ov) return; st.whole = false; measure(); const [u, v] = uvOf(viewNow(), new THREE.Vector3(x, 0, z)); winTo(st.F, u, v, jump, 450); },
    /* miesto: prelet k jeho záberu. opt.corners = rohy miesta [[x, z], …], opt.k = konkrétny pohľad, opt.a = pohľad najbližšie k azimutu.
       Z otočeného prehľadu ostane smer (najbližší záber miesta), z pohľadu zhora sa ide na miesto tiež zhora. */
    toPlace(id, opt = {}) {
      const P = PL[id]; if (!P || !st.on) return Promise.resolve(false);
      const go = ++st.go; measure();          // platí len posledné želanie: hosť sa medzitým mohol vrátiť na celý kemp alebo otvoriť iné miesto
      if (st.back && st.back.P === P && performance.now() - st.back.t < 450) {   // návrat hneď po odchode (izba -> žiadosť): bez preletu tam a späť
        Object.assign(st, st.back.st); st.tr = null; st.back = null; return Promise.resolve(true);
      }
      let k = opt.a != null ? nearestK(P, opt.a) : opt.k != null && P.ring.includes(opt.k) ? opt.k : null;
      if (st.P === P && !st.tr) {
        if (k != null && k !== onCap(P, st.a)) swap(k, 0);
        return Promise.resolve(true);
      }
      st.corners = opt.corners || null;
      const fromOv = st.P.ov, turned = fromOv && (st.t > 0 || nearestK(OVR, st.a) !== 0);
      let t1 = 0;
      if (k == null) { if (turned) { k = nearestK(P, st.a); if (st.t >= 1 && P.top) t1 = 1; } else k = bestK(P, st.corners); }
      const a1 = t1 ? st.a : angOf(P, k), tc = t1 ? P.top : P.caps[k];
      return brzo(tc.name).then(() => {
        if (!st.on || go !== st.go) return false;
        measure(); const cur = current(), was = { P: st.P, k: st.k, a: st.a, t: st.t, F: st.F, uc: st.uc, vc: st.vc };
        if (fromOv) st.ov = { a: st.a, t: st.t };
        Object.assign(st, { P, k, a: a1, t: t1, size: '', uc: 0.5, vc: 0.5, drag: null, tilt: null, tr: null, back: null }); st.fit = placeFit(P, st.corners); st.F = st.fit;
        poseNow(); preload(P, k);
        if (opt.jump || calm.matches) return true;
        if (fromOv) {                    // z prehľadu: najprv sa obraz priblíži k miestu (presne), potom prelet
          const keep = { P: st.P, k: st.k, a: st.a, t: st.t, F: st.F, uc: st.uc, vc: st.vc };
          Object.assign(st, was); const v = viewNow(), [u, q] = uvOf(v, P.c), f = fitPoints(v, corners(P, st.corners).map((p) => [p.x, p.z]), 14);
          st.F = Math.max(cur.pose.z * vw.ch, Math.min(f.F * 0.45, limits(v)[1])); st.uc = u; st.vc = q; const mid = poseNow(v); Object.assign(st, keep);
          run({ dur: 380, flat: true, a: cur.pose, b: mid, ca: cur.cap, sa: cur.s,
            done: () => cut(() => {}) });
        } else cut(() => {});
        return true;
      });
    },
    drop() { st.go++; },                   // hosť odišiel skôr, než sa záber miesta stiahol: na obraze ostane, čo tam je
    /* späť na prehľad (v natočení, z ktorého hosť k miestu prišiel): prelet nad miesto (presne v obraze prehľadu) a potom výrez s bodmi pts */
    toOverview(pts, opt = {}) {
      st.go++; measure(); st.all = opt.all || pts;
      if (st.P.ov) { api.frameOverview(pts, opt); return; }
      const cur = current(), P = st.P, o = st.ov || { a: angOf(OVR, 0), t: 0 };
      st.back = { P, t: performance.now(), st: { P, k: st.k, a: st.a, t: st.t, F: st.F, uc: st.uc, vc: st.vc, fit: st.fit, corners: st.corners } };
      const top = o.t >= 1 && !!OVR.top;
      Object.assign(st, { P: OVR, a: top ? o.a : angOf(OVR, nearestK(OVR, o.a)), t: top ? 1 : 0, drag: null, tilt: null, tr: null }); st.k = nearestK(OVR, st.a);
      const v = viewNow(), oc = capNow(), f = opt.wide && MUST ? wholeWin(v, limits(v)[0]) : fitPoints(v, pts, 14), [u, q] = uvOf(v, P.c), pf = fitPoints(v, corners(P, st.corners).map((p) => [p.x, p.z]), 14);
      st.F = Math.min(pf.F * 0.45, limits(v)[1]); st.uc = u; st.vc = q; settle(v); const midS = { F: st.F, uc: st.uc, vc: st.vc };
      st.F = opt.wide ? 0 : f.F * (opt.zoom || 1); st.uc = f.uc; st.vc = f.vc; poseNow(v); const end = { F: st.F, uc: st.uc, vc: st.vc }; Object.assign(st, midS); st.whole = !!(opt.wide && MUST); st.wsize = wsig();
      if (opt.jump || calm.matches) { Object.assign(st, end); return; }
      const go = () => { cut(() => { st.tr = null; Object.assign(st, midS); }); winTo(end.F, end.uc, end.vc, false, 520); };
      if (best(oc.name)) go(); else { run({ dur: 1e9, flat: true, a: cur.pose, b: cur.pose, ca: cur.cap, sa: cur.s }); const g = () => { if (st.P === OVR) go(); }; rych(oc.name).then(g, g); }
    },
    /* otočenie o jeden záber (dir > 0: kamera ide doľava, ako „Otočiť pohľad doľava“); zhora pootočenie o 45° */
    rotate(dir) {
      const P = st.P; if (!st.on || st.drag || st.tilt || (st.t > 0 && st.t < 1)) return;   // náklon (aj čakajúci na záber zhora) sa nepreruší
      if (!P.ov) {                         // miesto: o 30° ďalej, ďalší klik počas pohybu pokračuje od cieľa
        if (st.drag || st.tilt || (st.tr && !st.tr.aAt)) return; const w = st.wait && st.want && st.want.my === st.wait && st.want.P === P && st.want.a1 != null ? st.want : null, T = st.tr ? halt() : w, a = T ? T.a1 : st.a, t1 = T && T.t1 != null ? T.t1 : st.t;
        if (t1 >= 1) { glide(a + (dir > 0 ? 30 : -30), 1, T ? T.A : null); return; }
        const i = P.ring.indexOf(nearestK(P, a)), q = angOf(P, P.ring[(i + (dir > 0 ? 1 : -1) + P.ring.length) % P.ring.length]); if (P.ring.length > 1) glide(a + (dir > 0 ? fwd(q - a) : -fwd(a - q)), 0, T ? T.A : null); return;   // o jeden skutočný záber ďalej
      }
      const w = !st.tr && st.wait && st.want && st.want.my === st.wait && st.want.P === P ? st.want : null;   // čaká sa na sťahovanie záberov
      if (w && w.tilt) return;             // čakajúci náklon sa nepreruší
      if (st.tr || w) {                    // klik počas otáčania: z miesta, kde obraz práve je (pri čakaní od čakajúceho cieľa), o záber ďalej od cieľa (alebo späť)
        const T = w || halt(); if (!T) return;
        if (st.t >= 1) { rollTo(T.a1 + (dir > 0 ? 45 : -45), T.A); return; }
        const i = P.ring.indexOf(T.k); if (i >= 0) spinTo(P.ring[(i + (dir > 0 ? 1 : -1) + P.ring.length) % P.ring.length], dir, T.A); return;
      }
      if (st.t >= 1) { if (P.top) rollTo(st.a + (dir > 0 ? 45 : -45)); return; }
      if (P.ring.length < 2) return; const k0 = onCap(P, st.a) != null ? onCap(P, st.a) : nearestK(P, st.a), i = P.ring.indexOf(k0);
      spinTo(P.ring[(i + (dir > 0 ? 1 : -1) + P.ring.length) % P.ring.length], dir);
    },
    /* náklon tlačidlom: zhora (true) alebo šikmo (false) */
    tiltTo(top) { if (!st.on || st.tr || st.drag || st.tilt || !st.P.top) return Promise.resolve(false); if ((st.t >= 1) === !!top) return Promise.resolve(true); if (!st.P.ov) return glide(top ? st.a : naZaber(st.a), top ? 1 : 0); return tiltGo(top ? 1 : 0); },
    /* plus a mínus: priblíženie s bodom at = [x, z] v strede voľnej časti; ďalšie ťuknutie počas pohybu pokračuje od cieľa */
    zoomTo(f, at) {
      if (!st.on || (st.tr && !st.tr.goal)) return; measure(); const v = viewNow(), [lo, hi] = limits(v), g = st.tr ? st.tr.goal : st, [u, q] = at && st.P.ov ? uvOf(v, new THREE.Vector3(at[0], 0, at[1])) : [g.uc, g.vc];
      st.whole = false; winTo(clamp(g.F * f, lo, hi), u, q, false, 280);
    },
    front: (id) => { const P = PL[id]; return brzo(P.caps[P.ring.includes(0) ? 0 : P.ring[0]].name); },   // záber miesta spredu, dopredu do pamäte
    get busy() { return api.moving || !!dayT; }, get turning() { return !!st.wait || !!st.drag || !!st.tilt || (!!st.tr && !st.tr.goal); },
    zoom(f, cx, cy) {                    // priblíženie okolo bodu plátna (css px); bez bodu okolo stredu voľnej časti
      if (!st.on || st.tr) return; st.whole = false; measure();
      const px = cx != null ? cx : fcx(), py = cy != null ? cy : fcy(), w = windowOf(st.F, st.uc, st.vc), v0 = viewNow();
      const u = (w.x + px) / st.F, v = 1 - (w.y + py) / st.F, [lo, hi] = limits(v0), F = clamp(st.F * f, lo, hi);
      st.F = F; st.uc = (u * F - px + fcx()) / F; st.vc = 1 - ((1 - v) * F - py + fcy()) / F; settle(v0);
      if (st.drag) st.drag.A = anchor(); if (st.tilt) st.tilt.A = anchor();
    },
    pan(dx, dy) { if (!st.on || st.tr || !st.P.ov) return; st.whole = false; measure(); st.uc -= dx / st.F; st.vc += dy / st.F; settle(); if (st.drag) st.drag.A = anchor(); if (st.tilt) st.tilt.A = anchor(); },
    /* ťuk: bod na zemi pod prstom a bod na povrchu (strecha, koruna) podľa mapy výšok záberu prehľadu, ktorý je na obraze */
    hit(clientX, clientY) {
      const r = canvas.getBoundingClientRect(), ndc = new THREE.Vector2((clientX - r.left) / r.width * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
      const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, camera); const d = ray.ray.direction, E = ray.ray.origin;
      if (d.y > -0.003) return null;
      const ground = E.clone().addScaledVector(d, -E.y / d.y); let surf = null;
      if (st.P.ov && !st.tr && !st.drag && !st.tilt) {
        const k = onCap(st.P, st.a), c = st.t >= 1 ? st.P.top : st.t <= 0 && k != null ? st.P.caps[k] : null, H = c && cpuOf(c);
        if (H) {
          const [u, v] = uvOf(c, E.clone().add(d)), x = Math.round(clamp(u, 0, 1) * (H.w - 1)), y = Math.round((1 - clamp(v, 0, 1)) * (H.h - 1));
          const s = H.a[y * H.w + x] / 255, h = VMAX * s * s; surf = E.clone().addScaledVector(d, (h - E.y) / d.y);
        }
      }
      return { ground, surf };
    },
    /* otáčanie ťahom (do strán): na kruhu medzi zábermi, po pustení dobehne na najbližší záber; zhora voľne. deg = o koľko stupňov od začiatku ťahu */
    rotStart() {
      const P = st.P;
      if (!st.on || st.tilt || (P.ov && st.t > 0 && st.t < 1) || (st.tr && !st.tr.aAt)) return false;
      if (st.t >= 1 ? !P.top : P.ring.length < 2) return false;
      const T = halt(); st.seq++;
      st.drag = { a0: st.a, v: 0, tm: performance.now(), A: T ? T.A : anchor() }; return true;
    },
    rotMove(deg) {
      const g = st.drag; if (!g) return; const P = st.P, now = performance.now(), a = g.a0 + deg;
      g.v = lerp(g.v, (a - st.a) / Math.max(8, now - g.tm) * 1000, 0.5); g.tm = now; st.a = a;
      if (st.t < 1) { const n = near2(P, a); [n.a, n.b].forEach((k) => { rych(P.caps[k].name).catch(() => {}); }); }
      follow(viewNow(), g.A);
    },
    rotEnd(stoj) {                       // stoj = pustené tlačidlo: bez dobehu
      const g = st.drag; if (!g) return; st.drag = null; const v = !stoj && performance.now() - g.tm < 120 ? g.v : 0;
      const a = st.a + clamp(v * 0.22, -50, 50);   // rýchly ťah dobehne ďalej
      if (st.t >= 1) { if (Math.abs(a - st.a) > 0.5) rollTo(a, g.A); return; }
      if (!st.P.ov) { const a1 = naZaber(a), t1 = st.t > 0.5 ? 1 : 0; glide(t1 ? st.a : a1, t1, g.A, !t1 && !st.t && v * (a1 - st.a) > 0 && Math.abs(v) > 40 ? v : 0); return; }   // miesto dobehne na najbližší skutočný záber: medzi zábermi je obraz dopočítaný a koruny pri kamere sa rozťahovali
      spinTo(nearestK(st.P, a), 0, g.A);
    },
    /* náklon ťahom: d = zmena náklonu od začiatku ťahu (+1 = celý náklon k pohľadu zhora); po pustení dobehne hore alebo dole */
    tiltStart() {
      const P = st.P; if (!st.on || st.tr || st.drag || !P.top) return false;
      if (P.ov && st.t <= 0 && onCap(P, st.a) == null) return false;
      const aRing = P.ov && st.t >= 1 ? angOf(P, nearestK(P, st.a)) : st.a;
      st.seq++; st.tilt = { t0: st.t, aTop: st.a, aRing, A: anchor(), v: 0, tm: performance.now() }; [P.top, P.caps[nearestK(P, aRing)]].forEach((c) => { rych(c.name).catch(() => {}); }); return true;
    },
    tiltMove(d) {
      const g = st.tilt; if (!g) return; const now = performance.now(), t = clamp(g.t0 + d, 0, 1);
      g.v = lerp(g.v, (t - st.t) / Math.max(8, now - g.tm) * 1000, 0.5); g.tm = now; st.t = t; st.a = lerpA(g.aRing, g.aTop, t);
      follow(viewNow(), g.A);
    },
    tiltEnd() { const g = st.tilt; if (!g) return; const fast = performance.now() - g.tm < 120 ? g.v * 0.25 : 0; if (!st.P.ov) { st.tilt = null; const t1 = st.t + fast > 0.5 ? 1 : 0; glide(t1 ? st.a : naZaber(st.a), t1, g.A); return; } tiltGo(st.t + fast > 0.5 ? 1 : 0); },
    /* staré mená (ťah v pohľade na miesto), dx v css px */
    dragStart() { return api.rotStart(); }, dragMove(dx) { if (st.drag) api.rotMove(dx * 150 / Math.max(420, vw.cw)); }, dragEnd() { api.rotEnd(); },
    preloadPlace(id, list) { const P = PL[id]; if (P && st.on) { measure(); get(P.caps[bestK(P, list)].name); } },
    /* celý kemp spredu, nič nie je priblížené ani otočené: tlačidlo „Celý kemp“ vtedy netreba */
    /* dá sa ešte priblížiť a oddialiť (podľa toho sú zapnuté tlačidlá plus a mínus) */
    get range() { measure(); const [lo, hi] = limits(viewNow()), F = ((st.tr && st.tr.goal) || st).F; return [F < hi * 0.995, F > lo * 1.005]; },
    get home() { if (!st.P.ov || st.t > 0 || onCap(st.P, st.a) !== 0) return false; measure(); return st.F < limits(viewNow())[0] * 1.04; },
    /* „Celý kemp“: späť na najširší záber spredu */
    goHome(pts, opt = {}) {
      if (!st.on || !st.P.ov) return; measure(); st.all = pts;
      if (st.t <= 0 && onCap(OVR, st.a) === 0) { api.frameOverview(pts, opt); return; }
      cut(() => { Object.assign(st, { tr: null, drag: null, tilt: null, wait: 0, t: 0, k: 0, a: angOf(OVR, 0) }); st.seq++; const v = viewNow(), f = opt.wide && MUST ? wholeWin(v, limits(v)[0]) : fitPoints(v, pts, 14); st.F = f.F; st.uc = f.uc; st.vc = f.vc; settle(v); st.whole = !!(opt.wide && MUST); st.wsize = wsig(); });
    },
    /* pre skúšky: prehľad = povolený výrez, miesto = či záber naozaj kryje celú viditeľnú časť plátna */
    crop: () => { measure(); const v = viewNow(); if (!st.P.ov) { const w = windowOf(st.F, st.uc, st.vc), b = bare(); return { ok: w.x + b.x0 > -1 && w.x + b.x1 < st.F + 1 && w.y + b.y0 > -1 && w.y + b.y1 < st.F + 1, F: st.F, fit: st.fit }; } const c = cropOf(v), w = windowOf(st.F, st.uc, st.vc, v); return { ...c, F: st.F, lo: limits(v)[0], u: [w.x / st.F, (w.x + vw.cw) / st.F], v: [1 - (w.y + seen()) / st.F, 1 - w.y / st.F] }; },
    state: () => ({ on: st.on, kind: st.P.ov ? 'o' : 'p', id: st.P.ov ? null : st.P.id, k: st.k, a: Math.round(st.a * 10) / 10, t: +st.t.toFixed(3), F: Math.round(st.F), uc: +st.uc.toFixed(3), vc: +st.vc.toFixed(3),
      moving: !!st.tr || !!st.drag || !!st.tilt || !!st.wait, tr: !!st.tr, top: st.t >= 1, ring: st.P.ring.slice(), canTilt: !!st.P.top, loaded: [...store.values()].filter((s) => s.ok).map((s) => s.name) }),
    dispose() { store.forEach((s) => { if (s.ok) { s.col.dispose(); if (s.hgt && !s.cudzia) s.hgt.dispose(); } }); store.clear(); cpu.clear(); tie.forEach((s) => { if (s.t) s.t.dispose(); }); tie.clear(); [rtA, rtB, rtC].forEach((r) => { if (r) { r.depthTexture.dispose(); r.dispose(); } }); grid.dispose(); back.geometry.dispose(); [backMat, slozMat, lucMat].forEach((m) => m.dispose()); [relA, relB, filA, filB].forEach((m) => m.material.dispose()); },
  };
  if (window.__SKUSKA) { window.__PH = api; window.__uhol = (d, t) => { const P = st.P; st.tr = null; st.a = angOf(P, 0) + d; st.t = t || 0; const n = near2(P, st.a); return Promise.all([get(P.caps[n.a].name), get(P.caps[n.b].name), get(P.top.name)]).then(() => { settle(); return [P.id, n.a, n.b, n.w]; }); }; window.__svizny = () => [svizny, meraj]; }
  return api;
}
