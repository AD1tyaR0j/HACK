// BriefReady 3D "sorting" scene.
// Words from a messy client request swirl in a cloud, then fly (flipping, changing colour) onto
// three shelves: Confirmed, Unclear and Missing. Missing slots appear as dashed "?" chips.
// Runs on any <canvas data-scene>. Pauses off-screen; static frame with reduced motion;
// the wrapper keeps its HTML fallback if WebGL is unavailable.
import * as THREE from "./vendor/three.module.min.js";

const WORDS = [
  ["website", "confirmed"], ["modern", "unclear"], ["5 pages", "confirmed"], ["quickly", "unclear"],
  ["contact form", "confirmed"], ["maybe a blog", "unclear"], ["15 March 2027", "confirmed"],
  ["next Friday", "unclear"], ["Rs. 40,000", "confirmed"], ["affordable", "unclear"],
  ["WordPress", "confirmed"], ["ASAP", "unclear"],
];
const GHOSTS = ["Approver?", "Content?", "Hosting?", "Revisions?"];
const COLUMNS = [
  { key: "confirmed", title: "Confirmed", x: -1 },
  { key: "unclear", title: "Unclear", x: 0 },
  { key: "missing", title: "Missing", x: 1 },
];
const PALETTES = {
  light: {
    fog: "#f7f6f3", particle: "#4338ca",
    neutral: { bg: "#ffffff", fg: "#2a2b33", border: "#d3d0c9", dot: "#b9b6ae" },
    confirmed: { bg: "#dcf5e4", fg: "#14532d", border: "#22a05a", dot: "#22a05a" },
    unclear: { bg: "#fdf0cc", fg: "#6b4300", border: "#d69200", dot: "#d69200" },
    missing: { bg: "rgba(253,228,228,0.92)", fg: "#7f1d1d", border: "#d64545", dot: "#d64545" },
  },
  dark: {
    fog: "#0e0f13", particle: "#8b84ff",
    neutral: { bg: "#23242d", fg: "#e6e6ee", border: "#3a3b47", dot: "#5b5d6b" },
    confirmed: { bg: "#12301f", fg: "#a7ecc0", border: "#3fbf6c", dot: "#3fbf6c" },
    unclear: { bg: "#352708", fg: "#ffd98a", border: "#e0a526", dot: "#e0a526" },
    missing: { bg: "rgba(54,21,21,0.94)", fg: "#ffb4b4", border: "#e06060", dot: "#e06060" },
  },
};
// timeline (seconds): chaos, sorting, hold, release
const TL = { CH: 2.6, S: 2.4, H: 4.2, R: 1.8 };
TL.CYCLE = TL.CH + TL.S + TL.H + TL.R;
const CAPTIONS = [
  "A messy client message…",
  "Checking every phrase against 11 fields…",
  "Sorted: every chip traced to the client's words",
  "Paste a request to try it yourself",
];
const CHIP_H = 0.4, GAP = 2.45, ROW = 0.56, TOP = 1.5;

const clamp = (v) => Math.max(0, Math.min(1, v));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const lerp = (a, b, t) => a + (b - a) * t;
function rng(seed) { // mulberry32: same "random" cloud on every load
  return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function isDark() {
  const t = document.documentElement.getAttribute("data-theme");
  return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
}
function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
}
function chipTexture(text, style, { header = false, dashed = false } = {}) {
  const S = 2, fontPx = header ? 30 : 40, h = header ? 64 : 92, pad = header ? 24 : 32, dot = 26;
  const font = `${header ? 700 : 600} ${fontPx}px Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
  const label = header ? text.toUpperCase() : text;
  const m = document.createElement("canvas").getContext("2d");
  m.font = font;
  if (header) m.letterSpacing = "2px";
  const w = Math.ceil(m.measureText(label).width + pad * 2 + dot);
  const c = document.createElement("canvas");
  c.width = w * S; c.height = h * S;
  const ctx = c.getContext("2d");
  ctx.scale(S, S);
  roundRect(ctx, 2, 2, w - 4, h - 4, (h - 4) / 2.6);
  ctx.fillStyle = style.bg; ctx.fill();
  ctx.lineWidth = 2.5; ctx.strokeStyle = style.border;
  if (dashed) ctx.setLineDash([9, 7]);
  ctx.stroke(); ctx.setLineDash([]);
  ctx.beginPath(); ctx.arc(pad + 7, h / 2, 7, 0, Math.PI * 2); ctx.fillStyle = style.dot; ctx.fill();
  ctx.font = font; if (header) ctx.letterSpacing = "2px";
  ctx.fillStyle = style.fg; ctx.textBaseline = "middle";
  ctx.fillText(label, pad + dot, h / 2 + 1);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return { tex, aspect: w / h };
}

class SortScene {
  constructor(canvas) {
    this.canvas = canvas;
    this.wrap = canvas.closest(".scene-wrap");
    this.caption = this.wrap?.querySelector("[data-scene-caption]");
    this.reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100);
    this.root = new THREE.Group();
    this.scene.add(this.root);
    this.mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    this.visible = true;
    this.t0 = performance.now();
    this.tmp = new THREE.Vector3();
    this.build();
    this.resize();
    this.wrap?.classList.add("ready");

    new ResizeObserver(() => this.resize()).observe(canvas);
    const retheme = () => { this.dispose(); this.build(); this.frame(); };
    new MutationObserver(retheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", retheme);
    document.fonts?.ready.then(retheme);

    if (this.reduce) { this.frame(); return; }
    window.addEventListener("pointermove", (e) => {
      const r = canvas.getBoundingClientRect();
      this.mouse.tx = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width - 0.5) * 2));
      this.mouse.ty = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height - 0.5) * 2));
    }, { passive: true });
    new IntersectionObserver((es) => { this.visible = es[0].isIntersecting; this.loop(); }).observe(canvas);
    document.addEventListener("visibilitychange", () => this.loop());
    this.loop();
  }

  build() {
    const p = PALETTES[isDark() ? "dark" : "light"];
    this.scene.fog = new THREE.Fog(p.fog, 10, 19);
    const r = rng(7);
    this.panels = []; this.headers = []; this.chips = []; this.ghosts = [];

    for (const col of COLUMNS) {
      const x = col.x * GAP, ry = -col.x * 0.22;
      const geo = new THREE.PlaneGeometry(2.25, 4.4);
      const mat = new THREE.MeshBasicMaterial({ color: p[col.key].border, transparent: true, opacity: 0, depthWrite: false });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, -0.1, -0.4); mesh.rotation.y = ry;
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo),
        new THREE.LineBasicMaterial({ color: p[col.key].border, transparent: true, opacity: 0 }));
      edges.position.copy(mesh.position); edges.rotation.y = ry;
      this.root.add(mesh, edges);
      this.panels.push({ mat, edge: edges.material });

      const { tex, aspect } = chipTexture(col.title, p[col.key], { header: true });
      const hm = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false });
      const h = new THREE.Mesh(new THREE.PlaneGeometry(0.3 * aspect, 0.3), hm);
      h.position.set(x, 2.3, -0.2); h.rotation.y = ry;
      this.root.add(h);
      this.headers.push(hm);
    }

    const rows = { confirmed: 0, unclear: 0 };
    WORDS.forEach(([word, status], i) => {
      const neutral = chipTexture(word, p.neutral);
      const final = chipTexture(word, p[status]);
      const mat = new THREE.MeshBasicMaterial({ map: neutral.tex, transparent: true, side: THREE.DoubleSide, alphaTest: 0.02 });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(CHIP_H * final.aspect, CHIP_H), mat);
      this.root.add(mesh);
      const col = COLUMNS.find((c) => c.key === status);
      const row = rows[status]++;
      this.chips.push({
        mesh, mat, neutral: neutral.tex, final: final.tex, showing: "neutral",
        target: new THREE.Vector3(col.x * GAP, TOP - row * ROW, 0.02 * row), ry: -col.x * 0.22,
        delay: i * 0.075, rad: 1.3 + r() * 1.7, ph: r() * Math.PI * 2, sp: (0.18 + r() * 0.22) * (r() < 0.5 ? -1 : 1),
        by: -1.7 + r() * 3.4, wob: (r() - 0.5) * 0.7,
      });
    });
    GHOSTS.forEach((word, i) => {
      const { tex, aspect } = chipTexture(word, p.missing, { dashed: true });
      const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(CHIP_H * aspect, CHIP_H), mat);
      mesh.position.set(GAP, TOP - i * ROW, 0); mesh.rotation.y = -0.22;
      this.root.add(mesh);
      this.ghosts.push({ mesh, mat, i });
    });

    const pts = [];
    for (let i = 0; i < 140; i++) pts.push((r() - 0.5) * 12, (r() - 0.5) * 7, (r() - 0.5) * 6 - 1);
    const pg = new THREE.BufferGeometry();
    pg.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    this.dust = new THREE.Points(pg, new THREE.PointsMaterial({ color: p.particle, size: 0.035, transparent: true, opacity: 0.35, depthWrite: false }));
    this.scene.add(this.dust);
  }

  dispose() {
    const kill = (o) => { o.geometry?.dispose(); const m = o.material; if (m) { m.map?.dispose(); m.dispose(); } };
    this.root.traverse(kill);
    this.chips?.forEach((c) => { c.neutral.dispose(); c.final.dispose(); });
    this.root.clear();
    if (this.dust) { kill(this.dust); this.scene.remove(this.dust); }
  }

  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    const aspect = w / h, tan = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    this.camera.aspect = aspect;
    this.baseZ = Math.max(5.3 / (2 * tan), 7.5 / (2 * tan * aspect));
    this.camera.updateProjectionMatrix();
    this.frame();
  }

  loop() {
    if (this.reduce || this.raf || !this.visible || document.hidden) return;
    const tick = () => {
      this.raf = null;
      if (!this.visible || document.hidden) return;
      this.frame();
      this.raf = requestAnimationFrame(tick);
    };
    this.raf = requestAnimationFrame(tick);
  }

  frame() {
    const time = this.reduce ? 0 : (performance.now() - this.t0) / 1000;
    const T = this.reduce ? TL.CH + TL.S + 1 : time % TL.CYCLE;
    this.update(time, T);
    this.renderer.render(this.scene, this.camera);
  }

  update(time, T) {
    const { CH, S, H } = TL;
    const sortEnd = CH + S, holdEnd = CH + S + H;
    for (const c of this.chips) {
      let pr;
      if (T < CH) pr = 0;
      else if (T < sortEnd) pr = clamp((T - CH - c.delay) / 1.15);
      else if (T < holdEnd) pr = 1;
      else pr = 1 - clamp((T - holdEnd - c.delay * 0.5) / 1.1);
      const e = ease(pr);
      const a = c.ph + time * c.sp;
      this.tmp.set(Math.cos(a) * c.rad * 1.12, c.by + Math.sin(time * 0.8 + c.ph) * 0.3, Math.sin(a) * c.rad * 0.9);
      const m = c.mesh;
      m.position.lerpVectors(this.tmp, c.target, e);
      m.position.z += Math.sin(Math.PI * e) * 1.3;                       // arc toward the viewer mid-flight
      m.position.y += Math.sin(time * 1.6 + c.ph) * 0.025 * e;           // gentle bob on the shelf
      m.rotation.y = lerp(Math.sin(time * 0.5 + c.ph) * 0.5, c.ry, e) + e * Math.PI * 2; // flip
      m.rotation.z = (1 - e) * c.wob * Math.sin(time * 0.6 + c.ph);
      m.rotation.x = (1 - e) * 0.25 * Math.sin(time * 0.4 + c.ph);
      const want = e > 0.5 ? "final" : "neutral";
      if (c.showing !== want) { c.mat.map = want === "final" ? c.final : c.neutral; c.showing = want; }
    }
    const env = T < CH + 0.4 ? 0 : T < sortEnd + 0.2 ? clamp((T - CH - 0.4) / (S - 0.2))
      : T < holdEnd ? 1 : 1 - clamp((T - holdEnd) / 0.8);
    const ghost = T < sortEnd - 0.4 ? 0 : T < holdEnd ? clamp((T - sortEnd + 0.4) / 0.9) : 1 - clamp((T - holdEnd) / 0.6);
    this.panels.forEach((pn) => { pn.mat.opacity = 0.07 * env; pn.edge.opacity = 0.45 * env; });
    this.headers.forEach((h) => { h.opacity = env; });
    this.ghosts.forEach((g) => {
      const gi = clamp(ghost * 1.6 - g.i * 0.15);
      g.mat.opacity = gi;
      g.mesh.scale.setScalar(0.7 + 0.3 * ease(gi));
      g.mesh.position.y = TOP - g.i * ROW + Math.sin(time * 1.6 + g.i) * 0.025;
    });

    const mz = this.mouse;
    mz.x += (mz.tx - mz.x) * 0.05; mz.y += (mz.ty - mz.y) * 0.05;
    this.root.rotation.y = Math.sin(time * 0.22) * 0.1 + mz.x * 0.18;
    this.root.rotation.x = mz.y * 0.08;
    this.dust.rotation.y = time * 0.02;
    this.camera.position.set(mz.x * 0.5, 0.2 - mz.y * 0.35, this.baseZ || 12);
    this.camera.lookAt(0, 0.15, 0);

    if (this.caption) {
      const i = T < CH ? 0 : T < sortEnd ? 1 : T < holdEnd ? 2 : 3;
      if (this.capIdx !== i) { this.capIdx = i; this.caption.textContent = CAPTIONS[i]; }
    }
  }
}

document.querySelectorAll("canvas[data-scene]").forEach((c) => {
  try { new SortScene(c); } catch (err) { console.warn("3D scene unavailable; showing static fallback", err); }
});
