// Small procedural 3D models for the landing page's ideas (scope, responsibilities, timeline,
// done, paste, review, send, quote check, template, shield).
// One WebGL renderer draws every model into its <div data-model="..."> slot (scissor viewports),
// so the page uses a single WebGL context however many models there are.
// Without WebGL, the slots keep their SVG icon fallback.
import * as THREE from "./vendor/three.module.min.js";

const PAL = {
  light: { accent: "#0b63ce", ok: "#22a05a", warn: "#e0a21a", miss: "#d64545", paper: "#ffffff", ink: "#3d3f47",
    soft: "#cfe6ff", line: "#d8d5ce", shadow: 0.28, hemiSky: "#ffffff", hemiGround: "#d8d4ca" },
  dark: { accent: "#4cc2ff", ok: "#3fbf6c", warn: "#e8b03a", miss: "#e06060", paper: "#e8eef7", ink: "#2a2b35",
    soft: "#1d4f7a", line: "#a9a8b6", shadow: 0.55, hemiSky: "#bfe6ff", hemiGround: "#1a1b22" },
};
const isDark = () => {
  const t = document.documentElement.getAttribute("data-theme");
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
};
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- shared materials (recoloured on theme change) ---------- */
const M = {};
const std = (o = {}) => new THREE.MeshStandardMaterial({ roughness: 0.42, metalness: 0.05, ...o });
["accent", "ok", "warn", "miss", "paper", "ink", "soft", "line"].forEach((k) => { M[k] = std(); });
M.glass = new THREE.MeshStandardMaterial({ color: "#ffffff", transparent: true, opacity: 0.22, roughness: 0.05, metalness: 0.1, depthWrite: false });
M.paper.side = THREE.DoubleSide;
M.shadow = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, map: shadowTexture() });
function applyTheme() {
  const p = PAL[isDark() ? "dark" : "light"];
  ["accent", "ok", "warn", "miss", "paper", "ink", "soft", "line"].forEach((k) => M[k].color.set(p[k]));
  M.shadow.opacity = p.shadow;
  views.forEach((v) => { v.hemi.color.set(p.hemiSky); v.hemi.groundColor.set(p.hemiGround); });
}
function shadowTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"), grd = g.createRadialGradient(64, 64, 4, 64, 64, 62);
  grd.addColorStop(0, "rgba(0,0,0,0.55)"); grd.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

/* ---------- geometry helpers ---------- */
function rr(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
function extrude(shape, depth, mat, bevel = 0.04) {
  const g = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel,
    bevelSegments: 3, curveSegments: 10 });
  g.center();
  return new THREE.Mesh(g, mat);
}
const box = (w, h, d, mat) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
function paperSlab(w, h, lines) {
  const g = new THREE.Group();
  const slab = extrude(rr(w, h, 0.12), 0.05, M.paper, 0.03);
  g.add(slab);
  lines.forEach(([mat, y, len, x = 0]) => {
    const l = box(len, 0.11, 0.03, mat);
    l.position.set(-w / 2 + 0.22 + len / 2 + x, y, 0.07);
    g.add(l);
  });
  return g;
}
function checkShape(s = 1) {
  const sh = new THREE.Shape();
  sh.moveTo(-0.55 * s, 0.02 * s); sh.lineTo(-0.15 * s, -0.38 * s); sh.lineTo(0.58 * s, 0.35 * s);
  sh.lineTo(0.45 * s, 0.48 * s); sh.lineTo(-0.15 * s, -0.12 * s); sh.lineTo(-0.42 * s, 0.15 * s); sh.closePath();
  return sh;
}
const ease = (t) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);

/* ---------- the models: each returns { group, update(t, hover) } ---------- */
const BUILD = {
  // Scope: a fanned stack of pages with highlighted lines
  pages() {
    const group = new THREE.Group(), sheets = [];
    const L = [[M.ok, 0.55, 0.9], [M.line, 0.3, 1.0], [M.warn, 0.05, 0.6], [M.line, -0.2, 0.95], [M.line, -0.45, 0.7]];
    for (let i = 0; i < 3; i++) {
      const s = paperSlab(1.45, 1.85, i === 2 ? L : []);
      s.position.set(0, 0, i * 0.12);
      group.add(s); sheets.push(s);
    }
    group.rotation.set(-0.35, 0, 0);
    return { group, update(t, h) {
      sheets.forEach((s, i) => { s.rotation.z = (i - 1) * (0.14 + 0.05 * Math.sin(t * 1.4)) * (1 + h); s.position.x = (i - 1) * 0.12 * (1 + h); });
      group.rotation.y = Math.sin(t * 0.6) * 0.45;
    } };
  },

  // Responsibilities: two people passing a package (who provides content?)
  people() {
    const group = new THREE.Group();
    const person = (mat, x) => {
      const p = new THREE.Group();
      const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.32, 0.45, 6, 20), mat); body.position.y = -0.35;
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.27, 24, 18), mat); head.position.y = 0.38;
      p.add(body, head); p.position.x = x; group.add(p); return p;
    };
    const a = person(M.accent, -0.95), b = person(M.warn, 0.95);
    const pkg = new THREE.Group();
    pkg.add(box(0.58, 0.48, 0.58, M.paper));
    const tape = box(0.6, 0.1, 0.6, M.ok); pkg.add(tape);
    group.add(pkg);
    return { group, update(t, h) {
      const k = Math.sin(t * (1.3 + h * 1.2));
      pkg.position.set(k * 0.62, 0.1 + (1 - k * k) * 0.45, 0.2);
      pkg.rotation.y = t * 1.2; pkg.rotation.z = k * 0.4;
      a.rotation.z = -0.12 * Math.max(0, -k); b.rotation.z = 0.12 * Math.max(0, k);
      group.rotation.y = Math.sin(t * 0.5) * 0.35;
    } };
  },

  // Timeline: a clock with running hands
  clock() {
    const group = new THREE.Group();
    const face = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 0.16, 56), M.paper); face.rotation.x = Math.PI / 2;
    const rim = new THREE.Mesh(new THREE.TorusGeometry(1, 0.1, 18, 64), M.accent);
    group.add(face, rim);
    for (let i = 0; i < 12; i++) {
      const tk = box(0.05, i % 3 ? 0.1 : 0.2, 0.04, M.ink), a = (i / 12) * Math.PI * 2;
      tk.position.set(Math.sin(a) * 0.8, Math.cos(a) * 0.8, 0.1); tk.rotation.z = -a; group.add(tk);
    }
    const hand = (len, w, mat, z) => { const g = new THREE.Group(); const m = box(w, len, 0.04, mat); m.position.y = len / 2 - 0.08; g.add(m); g.position.z = z; group.add(g); return g; };
    const hr = hand(0.5, 0.09, M.ink, 0.12), mn = hand(0.74, 0.06, M.miss, 0.15);
    const pin = new THREE.Mesh(new THREE.SphereGeometry(0.08, 16, 12), M.ink); pin.position.z = 0.17; group.add(pin);
    return { group, update(t, h) {
      mn.rotation.z = -t * (1.4 + h * 4); hr.rotation.z = -t * (0.12 + h * 0.35);
      group.rotation.y = Math.sin(t * 0.55) * 0.5; group.rotation.x = -0.12;
    } };
  },

  // Definition of done: a medal with a check
  check() {
    const group = new THREE.Group();
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.13, 20, 60), M.ok);
    const disk = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.8, 0.12, 48), M.paper); disk.rotation.x = Math.PI / 2;
    const tick = extrude(checkShape(1.05), 0.12, M.ok, 0.03); tick.position.z = 0.1;
    const rib = (x, rz) => { const r = box(0.3, 0.75, 0.05, M.accent); r.position.set(x, -1.05, -0.06); r.rotation.z = rz; return r; };
    group.add(rib(-0.25, 0.25), rib(0.25, -0.25), disk, ring, tick);
    group.position.y = 0.2;
    return { group, update(t, h) {
      group.rotation.y = h > 0.05 ? group.rotation.y + 0.06 * h : Math.sin(t * 0.9) * 0.6;
      group.position.y = 0.2 + Math.sin(t * 1.6) * 0.05;
    } };
  },

  // Paste: a chat bubble with typing dots
  chat() {
    const group = new THREE.Group();
    const s = rr(2.1, 1.3, 0.38);
    const tail = new THREE.Shape(); tail.moveTo(-0.65, -0.6); tail.lineTo(-0.95, -1.0); tail.lineTo(-0.25, -0.62);
    const bubble = new THREE.Group();
    bubble.add(extrude(s, 0.28, M.accent, 0.06));
    const tm = extrude(tail, 0.28, M.accent, 0.04); tm.position.set(-0.6, -0.62, 0); bubble.add(tm);
    group.add(bubble);
    const dots = [-0.5, 0, 0.5].map((x) => { const d = new THREE.Mesh(new THREE.SphereGeometry(0.15, 20, 14), M.paper); d.position.set(x, 0, 0.25); group.add(d); return d; });
    return { group, update(t, h) {
      dots.forEach((d, i) => { d.position.y = Math.max(0, Math.sin(t * (4 + h * 4) - i * 0.7)) * 0.16; });
      group.rotation.y = Math.sin(t * 0.6) * 0.4; group.rotation.x = Math.sin(t * 0.8) * 0.06;
    } };
  },

  // Review: a magnifier sweeping a document with green/amber highlights
  lens() {
    const group = new THREE.Group();
    const doc = paperSlab(1.7, 1.9, [[M.ok, 0.6, 1.0], [M.line, 0.32, 1.15], [M.warn, 0.04, 0.7], [M.line, -0.24, 1.1], [M.ok, -0.52, 0.8]]);
    doc.rotation.x = -0.55; doc.position.y = -0.15;
    group.add(doc);
    const mag = new THREE.Group();
    mag.add(new THREE.Mesh(new THREE.TorusGeometry(0.48, 0.08, 18, 48), M.ink));
    const glass = new THREE.Mesh(new THREE.CircleGeometry(0.46, 40), M.glass); mag.add(glass);
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 0.7, 16), M.accent);
    handle.position.set(0.5, -0.5, 0); handle.rotation.z = Math.PI / 4; mag.add(handle);
    mag.position.z = 0.75; group.add(mag);
    return { group, update(t, h) {
      const sp = 0.9 + h * 1.5;
      mag.position.x = Math.sin(t * sp) * 0.45; mag.position.y = Math.cos(t * sp * 0.7) * 0.35 + 0.05;
      mag.rotation.z = Math.sin(t * sp) * 0.15;
      group.rotation.y = Math.sin(t * 0.4) * 0.3;
    } };
  },

  // Send: a paper plane with a trail
  plane() {
    const group = new THREE.Group(), plane = new THREE.Group();
    const v = [0, 0, 1.15, -0.95, 0.05, -0.6, 0, 0, -0.45, 0.95, 0.05, -0.6, 0, -0.38, -0.6];
    const idx = [0, 1, 2, 0, 2, 3, 0, 2, 4];
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.setIndex(idx); g.computeVertexNormals();
    const pm = M.soft.clone(); pm.flatShading = true; pm.side = THREE.DoubleSide;
    const mesh = new THREE.Mesh(g, pm); plane.add(mesh);
    const edge = new THREE.LineSegments(new THREE.EdgesGeometry(g), new THREE.LineBasicMaterial({ color: "#0b63ce", transparent: true, opacity: 0.6 }));
    plane.add(edge);
    plane.rotation.y = Math.PI / 2 - 0.35;
    plane.scale.setScalar(1.35);
    group.add(plane);
    group.rotation.x = 0.55; // look down onto the wings
    const trail = Array.from({ length: 7 }, (_, i) => { const d = new THREE.Mesh(new THREE.SphereGeometry(0.085 - i * 0.009, 12, 10), M.accent); group.add(d); return d; });
    const path = (t) => new THREE.Vector3(Math.sin(t) * 0.55, Math.sin(t * 2) * 0.28, Math.cos(t) * 0.3);
    return { group, update(t, h) {
      const s = t * (0.9 + h * 1.6), p = path(s);
      plane.position.copy(p);
      plane.rotation.z = -Math.cos(s) * 0.45; plane.rotation.x = -Math.cos(s * 2) * 0.25;
      trail.forEach((d, i) => { d.position.copy(path(s - 0.1 * (i + 1))).add(new THREE.Vector3(-0.75 - i * 0.19, 0, 0)); });
      pm.color.copy(M.soft.color);
    } };
  },

  // Quote check: two 3D quotation marks
  quote() {
    const group = new THREE.Group();
    const mark = (x) => {
      const m = new THREE.Group();
      const head = new THREE.Shape(); head.absarc(0, 0, 0.34, 0, Math.PI * 2, false);
      const tail = new THREE.Shape(); tail.moveTo(0.33, -0.05); tail.quadraticCurveTo(0.36, -0.62, -0.25, -0.85); tail.quadraticCurveTo(0.05, -0.48, -0.02, -0.28); tail.closePath();
      const hm = extrude(head, 0.22, M.accent, 0.05), tm = extrude(tail, 0.22, M.accent, 0.04);
      tm.position.set(0.08, -0.42, 0);
      m.add(hm, tm); m.position.x = x; m.rotation.z = Math.PI; group.add(m); return m;
    };
    const a = mark(-0.45), b = mark(0.45);
    group.position.y = -0.1;
    return { group, update(t, h) {
      a.position.y = Math.sin(t * 1.5) * 0.06; b.position.y = Math.sin(t * 1.5 + 1) * 0.06;
      group.rotation.y = Math.sin(t * (0.7 + h)) * 0.6;
    } };
  },

  // Template brief: filled lines (confirmed) and dashed "to be confirmed" lines
  doc() {
    const group = new THREE.Group();
    const d = paperSlab(1.6, 2.0, [[M.ok, 0.65, 1.05], [M.ok, 0.38, 0.75]]);
    for (let r = 0; r < 3; r++) for (let i = 0; i < 4; i++) {
      const dash = box(0.18, 0.09, 0.03, M.warn); dash.position.set(-0.58 + i * 0.27, 0.05 - r * 0.3, 0.07); d.add(dash);
    }
    group.add(d);
    const seal = new THREE.Group();
    const disk = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.1, 32), M.ok); disk.rotation.x = Math.PI / 2;
    const tk = extrude(checkShape(0.38), 0.06, M.paper, 0.015); tk.position.z = 0.07;
    seal.add(disk, tk); seal.position.set(0.55, -0.75, 0.15); group.add(seal);
    return { group, update(t, h) {
      group.rotation.y = Math.sin(t * 0.6) * 0.45; group.rotation.x = -0.15;
      seal.rotation.z = Math.sin(t * 2) * 0.12; seal.scale.setScalar(1 + h * 0.2 + Math.sin(t * 3) * 0.03);
    } };
  },

  // Injection-proof: a shield with a check
  shield() {
    const group = new THREE.Group();
    const s = new THREE.Shape();
    s.moveTo(0, 1); s.quadraticCurveTo(0.5, 0.95, 0.85, 0.75); s.lineTo(0.85, 0.1);
    s.quadraticCurveTo(0.8, -0.6, 0, -1.05); s.quadraticCurveTo(-0.8, -0.6, -0.85, 0.1);
    s.lineTo(-0.85, 0.75); s.quadraticCurveTo(-0.5, 0.95, 0, 1);
    const body = extrude(s, 0.22, M.accent, 0.07);
    const tk = extrude(checkShape(0.95), 0.1, M.paper, 0.03); tk.position.set(0, 0, 0.2);
    group.add(body, tk);
    return { group, update(t, h) {
      group.rotation.y = Math.sin(t * 0.8) * 0.55;
      group.scale.setScalar(1 + h * 0.06 + Math.sin(t * 2.2) * 0.015 * (1 + h * 3));
    } };
  },
};

/* ---------- one renderer, many viewports ---------- */
const views = [];
let renderer, canvas, raf = null, t0 = performance.now();

function makeView(el) {
  const build = BUILD[el.dataset.model];
  if (!build) return null;
  const scene = new THREE.Scene();
  const hemi = new THREE.HemisphereLight("#ffffff", "#d8d4ca", 1.6);
  const key = new THREE.DirectionalLight("#ffffff", 2.2); key.position.set(2.5, 3, 4);
  const rim = new THREE.DirectionalLight("#9fd8ff", 0.9); rim.position.set(-3, 1, -2);
  scene.add(hemi, key, rim);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
  camera.position.set(0, 0.25, 6.4); camera.lookAt(0, 0, 0);
  const model = build();
  const holder = new THREE.Group(); holder.add(model.group); scene.add(holder);
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.9), M.shadow);
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = -1.35; scene.add(shadow);
  return { el, card: el.closest(".card") || el, scene, camera, hemi, model, holder, shadow, visible: false, appear: 0, hov: 0, seed: Math.random() * 10 };
}

function frame() {
  raf = null;
  const t = reduce ? 1.2 : (performance.now() - t0) / 1000;
  const W = window.innerWidth, H = window.innerHeight;
  renderer.setScissorTest(false);
  renderer.clear();
  renderer.setScissorTest(true);
  let any = false;
  for (const v of views) {
    if (!v.visible) continue;
    const r = v.el.getBoundingClientRect();
    if (r.bottom < 0 || r.top > H || r.width < 2) continue;
    const reveal = v.el.closest(".reveal");
    if (reveal && !reveal.classList.contains("in")) { any = true; continue; }
    any = true;
    v.appear = reduce ? 1 : Math.min(1, v.appear + 0.035);
    v.hov += ((v.card.matches(":hover") ? 1 : 0) - v.hov) * 0.08;
    const a = ease(v.appear);
    v.holder.scale.setScalar(0.55 + 0.45 * a + v.hov * 0.06);
    v.holder.position.y = (1 - a) * -0.5 + v.hov * 0.12;
    v.holder.rotation.y = (1 - a) * -1.2;
    v.shadow.scale.setScalar(1 - v.hov * 0.12);
    v.model.update(t + v.seed, v.hov);
    v.camera.aspect = r.width / r.height; v.camera.updateProjectionMatrix();
    const y = H - r.bottom;
    renderer.setViewport(r.left, y, r.width, r.height);
    renderer.setScissor(r.left, y, r.width, r.height);
    renderer.render(v.scene, v.camera);
  }
  if (any && !reduce && !document.hidden) raf = requestAnimationFrame(frame);
}
function kick() { if (!raf) raf = requestAnimationFrame(frame); }

function init() {
  const slots = [...document.querySelectorAll("[data-model]")];
  if (!slots.length) return;
  canvas = document.createElement("canvas");
  canvas.className = "models-canvas";
  canvas.setAttribute("aria-hidden", "true");
  document.body.appendChild(canvas);
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.autoClear = false;
  const resize = () => { renderer.setSize(window.innerWidth, window.innerHeight, false); kick(); };
  resize();

  slots.forEach((el) => { const v = makeView(el); if (v) views.push(v); });
  applyTheme();
  document.documentElement.classList.add("models-ready");

  const io = new IntersectionObserver((es) => {
    es.forEach((e) => { const v = views.find((x) => x.el === e.target); if (v) v.visible = e.isIntersecting; });
    kick();
  }, { rootMargin: "80px 0px" });
  views.forEach((v) => io.observe(v.el));
  window.addEventListener("resize", resize);
  window.addEventListener("scroll", kick, { passive: true });
  document.addEventListener("visibilitychange", kick);
  document.addEventListener("pointerover", kick, { passive: true });
  new MutationObserver(() => { applyTheme(); kick(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { applyTheme(); kick(); });
  // reveal classes are toggled by fx.js; re-check while sections animate in
  new MutationObserver(kick).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["class"] });
  kick();
}

try { init(); } catch (err) {
  document.documentElement.classList.remove("models-ready");
  canvas?.remove();
  console.warn("3D models unavailable; keeping icons", err);
}
