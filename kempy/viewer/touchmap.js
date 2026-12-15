/* Dotykové ovládanie prehľadu kempu (telefón, tablet), ako na mapách v telefóne. Spätná väzba z iPhonu 15. 12. 2026: kemp sa nedal otáčať ani nakloniť
   (len pohľad zhora) a priblíženie bolo príliš citlivé a nepresné.
   - jeden prst posúva: bod zeme pod prstom ostáva pod prstom (1 : 1), po pustení mapa dobehne podľa rýchlosti prsta
   - dva prsty: roztiahnutie približuje, otočenie otáča a posun posúva, všetko okolo bodu zeme medzi prstami, ktorý sa nehýbe
   - dva prsty spolu nahor alebo nadol nakláňajú pohľad (od pohľadu zhora po najnižší sklon ako na počítači)
   Otáčanie sa zapne až po zreteľnom pootočení (7°) a náklon len pri súbežnom zvislom pohybe oboch prstov, aby sa mapa pri obyčajnom
   priblížení sama nestáčala ani nenakláňala (to bol dôvod, prečo sa otáčanie na mobile 11. 12. vyplo).
   OrbitControls dotyky v prehľade nespracúva (touches = -1); jeho update() potom ustráži vzdialenosť, sklon a hranice kempu. */
import * as THREE from 'three';

export function touchMap({ el, camera, controls, active, onStart }) {
  const pts = new Map(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), UP = new THREE.Vector3(0, 1, 0);
  let g = null, raf = 0;                 // g = prebiehajúce gesto
  const ground = (x, y, out) => {        // bod zeme pod miestom obrazovky (css px), null nad obzorom
    const r = el.getBoundingClientRect();
    ndc.set(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
    camera.updateMatrixWorld(); ray.setFromCamera(ndc, camera);
    if (ray.ray.direction.y > -0.02) return null;               // takmer vodorovný lúč: bod by bol nekonečne ďaleko
    return ray.ray.intersectPlane(plane, out || new THREE.Vector3());
  };
  const move = (d) => { camera.position.add(d); controls.target.add(d); };
  function scaleAbout(c, k) { camera.position.sub(c).multiplyScalar(k).add(c); controls.target.sub(c).multiplyScalar(k).add(c); }
  function rotAbout(c, a) {
    const q = new THREE.Quaternion().setFromAxisAngle(UP, a);
    camera.position.sub(c).applyQuaternion(q).add(c); controls.target.sub(c).applyQuaternion(q).add(c);
  }
  function tilt(a) {                     // sklon okolo cieľa; hranice ustráži controls.update()
    const off = camera.position.clone().sub(controls.target), s = new THREE.Spherical().setFromVector3(off);
    s.phi = Math.min(controls.maxPolarAngle, Math.max(0.02, s.phi + a)); off.setFromSpherical(s); camera.position.copy(controls.target).add(off);
  }
  const dist = () => camera.position.distanceTo(controls.target);
  function stopGlide() { cancelAnimationFrame(raf); raf = 0; }
  function glide(v) {                    // dobeh po pustení: rýchlosť v m/s klesá ako pri posúvaní stránky (Apple: 0,998 za ms)
    stopGlide(); let t0 = performance.now();
    const step = (t) => {
      const dt = Math.min(48, t - t0); t0 = t; v.multiplyScalar(Math.pow(0.996, dt));
      if (v.length() < 0.4 || !active()) { raf = 0; return; }
      move(v.clone().multiplyScalar(dt / 1000)); controls.update(); raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
  }
  function begin() {                     // nové gesto pri každej zmene počtu prstov, aby nič neskočilo
    const a = [...pts.values()];
    g = { n: a.length, kind: a.length === 1 ? 'pan' : null, twist: 0, hist: [], last: a.map((p) => ({ x: p.x, y: p.y })), start: a.map((p) => ({ x: p.x, y: p.y })) };
  }
  el.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'touch' || !active()) return;
    stopGlide(); if (onStart) onStart();
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); try { el.setPointerCapture(e.pointerId); } catch (_) { /* prst už nie je na plátne */ }
    begin();
  });
  el.addEventListener('pointermove', (e) => {
    const p = pts.get(e.pointerId); if (!p || !active()) return;
    p.x = e.clientX; p.y = e.clientY;
    const a = [...pts.values()]; if (!g || a.length !== g.n) return;
    const L = g.last;
    if (a.length === 1) {
      const g0 = ground(L[0].x, L[0].y), g1 = ground(a[0].x, a[0].y);
      if (g0 && g1) { const d = g0.sub(g1); move(d); g.hist.push([e.timeStamp, d.clone()]); while (g.hist.length > 6) g.hist.shift(); }
    } else {
      const [p0, p1] = a, dNow = Math.hypot(p1.x - p0.x, p1.y - p0.y);
      let fresh = false;
      if (!g.kind) {                     // rozhodnutie podľa prvých ~12 px pohybu: náklon (oba prsty spolu zvislo) alebo mapa (priblíženie, otočenie, posun)
        const s0 = g.start, m0 = { x: p0.x - s0[0].x, y: p0.y - s0[0].y }, m1 = { x: p1.x - s0[1].x, y: p1.y - s0[1].y };
        const go = Math.max(Math.hypot(m0.x, m0.y), Math.hypot(m1.x, m1.y));
        if (go > 12) {
          const spread = Math.abs(dNow - Math.hypot(s0[1].x - s0[0].x, s0[1].y - s0[0].y));
          g.kind = m0.y * m1.y > 0 && Math.abs(m0.y) > 2 * Math.abs(m0.x) && Math.abs(m1.y) > 2 * Math.abs(m1.x) && spread < go * 0.5 ? 'tilt' : 'map'; fresh = true;
        }
      }
      const [q0, q1] = fresh ? g.start : L;   // po rozhodnutí sa použije celý pohyb od začiatku gesta, nič sa nestratí
      const mid = { x: (p0.x + p1.x) / 2, y: (p0.y + p1.y) / 2 }, pm = { x: (q0.x + q1.x) / 2, y: (q0.y + q1.y) / 2 }, dWas = Math.hypot(q1.x - q0.x, q1.y - q0.y);
      let da = Math.atan2(p1.y - p0.y, p1.x - p0.x) - Math.atan2(q1.y - q0.y, q1.x - q0.x); if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI;
      if (g.kind === 'tilt') tilt(-(mid.y - pm.y) * 0.006);
      else if (g.kind === 'map') {
        const c = ground(pm.x, pm.y);
        if (c) {
          if (dWas > 8 && dNow > 8) {    // priblíženie presne podľa roztiahnutia prstov, v hraniciach vzdialenosti
            const d = dist(), want = Math.min(controls.maxDistance, Math.max(controls.minDistance, d * dWas / dNow));
            scaleAbout(c, want / d);
          }
          g.twist += da;
          if (g.rot) rotAbout(c, da); else if (Math.abs(g.twist) > 0.12) { g.rot = true; rotAbout(c, g.twist); }   // od zapnutia otáča aj o pootočenie, ktoré sa nazbieralo pred ním
          const c2 = ground(mid.x, mid.y); if (c2) move(c.sub(c2));   // bod zeme medzi prstami ostane medzi prstami
        }
      }
    }
    g.last = a.map((q) => ({ x: q.x, y: q.y }));
    controls.update();
  });
  const end = (e) => {
    if (!pts.has(e.pointerId)) return;
    const was = g; pts.delete(e.pointerId);
    if (pts.size) { begin(); return; }   // ostal jeden prst: pokračuje posun od jeho miesta
    g = null;
    if (e.type === 'pointerup' && was && was.kind === 'pan' && was.hist.length > 1 && active()) {   // dobeh len po svižnom pohybe (posledných 100 ms)
      const h = was.hist.filter((x) => e.timeStamp - x[0] < 100); if (h.length < 2) return;
      const v = new THREE.Vector3(); h.slice(1).forEach((x) => v.add(x[1])); const dt = (h[h.length - 1][0] - h[0][0]) / 1000;
      if (dt > 0.008) glide(v.multiplyScalar(1 / dt));
    }
  };
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  return { stop() { stopGlide(); pts.clear(); g = null; }, get busy() { return pts.size > 0 || !!raf; } };
}
