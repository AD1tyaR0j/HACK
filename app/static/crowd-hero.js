"use strict";
/* Landing hero: a crowd of clients walks past. A vague request pops up over one person,
   Scopelight types the question to ask, throws it along an arc, and a confirmed answer
   comes back. Inspired by "signal-led" crowd heroes; people are original hand-drawn style SVG
   characters drawn here (no external images, no libraries). Pauses off-screen; a still frame with
   reduced motion. */
(() => {
  const root = document.querySelector(".ch");
  if (!root) return;

  const REACHES = [
    { tag: "Unclear", tc: "unclear", ask: "Need a website asap 🙏", lab: "Question", line: "What date do you need it live by?", rtag: "Confirmed", rc: "confirmed", reply: "Live by 15 March 2027" },
    { tag: "Unclear", tc: "unclear", ask: "Make it modern, kind of like Apple", lab: "Question", line: "Can you share 2–3 sites you like?", rtag: "Confirmed", rc: "confirmed", reply: "Like airbnb.com and notion.so" },
    { tag: "Missing", tc: "missing", ask: "Budget? Let's discuss later", lab: "Question", line: "What budget range works for you?", rtag: "Confirmed", rc: "confirmed", reply: "₹40,000 to ₹50,000" },
    { tag: "Unclear", tc: "unclear", ask: "Website jaldi chahiye, booking bhi shayad", lab: "Question", line: "Online booking at launch, or later?", rtag: "Confirmed", rc: "confirmed", reply: "Haan, booking at launch" },
    { tag: "Unclear", tc: "unclear", ask: "Maybe a blog… not sure", lab: "Question", line: "Do you need the blog at launch?", rtag: "Out of scope", rc: "excluded", reply: "Not at launch, later" },
  ];

  /* ---------- hand-drawn monochrome characters (original), generated as SVG data URIs ----------
     Upper bodies in ink line art: white faces, solid black hair, patterned clothes, a white
     sticker edge. Parts are mixed from a seed so every person looks different. */
  const INK = "#18181b", G1 = "#ededed", G2 = "#bdbdbd", G3 = "#3b3b40";
  function figure(seed) {
    const r = (n) => { seed = (seed * 9301 + 49297) % 233280; return Math.floor((seed / 233280) * n); };
    const S = `stroke="${INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"`;
    const rx = 17 + r(4), ry = 21 + r(4), cy = 50;
    const hairKind = r(9), top = r(6), face = r(4), glasses = r(10) < 4, fh = r(6), pose = r(3);
    const id = "c" + r(1e5);

    // clothes
    const body = `M18 152 L21 108 Q24 89 44 85 L52 82 Q60 88 68 82 L76 85 Q96 89 99 108 L102 152 Z`;
    let cloth = "", over = "";
    if (top === 0) cloth = `<path d="${body}" fill="#fff" ${S}/>`;                                     // plain tee
    if (top === 1) cloth = `<path d="${body}" fill="${INK}" ${S}/><path d="M60 108 l4 9 h9 l-7 6 l3 10 l-9 -6 l-9 6 l3 -10 l-7 -6 h9 z" fill="#fff"/>`; // black tee, star
    if (top === 2) cloth = `<path d="${body}" fill="#fff" ${S}/><g clip-path="url(#${id})" stroke="${INK}" stroke-width="3.2">${
      Array.from({ length: 9 }, (_, i) => `<path d="M10 ${96 + i * 7}h100"/>`).join("")}</g>`;  // stripes
    if (top === 3) cloth = `<path d="${body}" fill="${G3}" ${S}/><g clip-path="url(#${id})" fill="#fff">${
      Array.from({ length: 40 }, (_, i) => `<circle cx="${14 + (i % 8) * 13 + ((i >> 3) % 2) * 6}" cy="${94 + (i >> 3) * 12}" r="1.3"/>`).join("")}</g>`; // dotted sweater
    if (top === 4) { cloth = `<path d="${body}" fill="${G1}" ${S}/>`;                                  // hoodie
      over = `<path d="M38 88 Q60 112 82 88" fill="none" ${S}/><path d="M53 101v16M67 101v16" ${S}/><circle cx="53" cy="118" r="1.8" fill="${INK}"/><circle cx="67" cy="118" r="1.8" fill="${INK}"/>`; }
    if (top === 5) { cloth = `<path d="${body}" fill="#fff" ${S}/><g clip-path="url(#${id}i)" stroke="${INK}" stroke-width="3">${
      Array.from({ length: 9 }, (_, i) => `<path d="M40 ${94 + i * 7}h40"/>`).join("")}</g>`;           // jacket over striped tee
      over = `<path d="M50 84 L46 108 L54 118 L52 152 M70 84 L74 108 L66 118 L68 152" fill="none" ${S}/>`; }
    const clips = `<clipPath id="${id}"><path d="${body}"/></clipPath><clipPath id="${id}i"><path d="M52 84 L48 152 H72 L68 84 Z"/></clipPath>`;

    // hands: some hold a phone in front
    const sleeve = top === 1 || top === 3 ? G3 : top === 4 ? G1 : "#fff";
    const hands = pose === 0
      ? `<path d="M22 146 Q30 128 50 124" fill="none" stroke="${INK}" stroke-width="16" stroke-linecap="round"/><path d="M22 146 Q30 128 50 124" fill="none" stroke="${sleeve}" stroke-width="10.5" stroke-linecap="round"/>
         <rect x="54" y="104" width="16" height="25" rx="3.5" transform="rotate(-14 62 116)" fill="${G3}" ${S}/><rect x="57" y="107" width="10" height="17" rx="1.5" transform="rotate(-14 62 116)" fill="#fff"/>
         <path d="M48 118 q8 -6 14 2 q1 7 -6 8 q-7 0 -8 -10z" fill="#fff" ${S}/>`
      : pose === 1 ? `<path d="M30 112 Q33 130 31 152M90 112 Q87 130 89 152" fill="none" ${S}/>` : "";

    // hair behind the head
    const blob = (cx, cy, R, n) => Array.from({ length: n }, (_, i) => { const a = (i / n) * 6.283;
      return `<circle cx="${(cx + Math.cos(a) * R).toFixed(1)}" cy="${(cy + Math.sin(a) * R * 0.86).toFixed(1)}" r="${(R * 0.42).toFixed(1)}"/>`; }).join("");
    let back = "", front = "";
    if (hairKind === 0) { back = `<g fill="${INK}" ${S}>${blob(60, 40, 24, 13)}<circle cx="60" cy="40" r="24"/></g>`;   // afro
      front = `<g stroke="#fff" stroke-width="1.6" stroke-linecap="round">${Array.from({ length: 14 }, (_, i) => `<path d="M${40 + (i * 37) % 42} ${20 + (i * 13) % 22}l2 1"/>`).join("")}</g>`; }
    if (hairKind === 1) back = `<path d="M40 44 Q36 18 60 18 Q86 18 81 44 L84 92 Q74 98 66 90 L64 60 H56 L54 90 Q46 98 36 92 Z" fill="${INK}" ${S}/>`; // long
    if (hairKind === 2) front = `<path d="M${60 - rx - 1} 46 Q${58 - rx} 22 60 22 Q${62 + rx} 20 ${60 + rx + 1} 44 Q74 32 64 34 Q52 36 ${60 - rx + 2} 44 Z" fill="${INK}" ${S}/>`; // quiff
    if (hairKind === 3) front = `<path d="M${60 - rx} 44 Q${60 - rx} 24 60 24 Q${60 + rx} 24 ${60 + rx} 44 Q70 34 60 34 Q50 34 ${60 - rx} 44 Z" fill="${G2}" ${S}/>`; // buzz
    if (hairKind === 4) front = `<path d="M47 34l3 -5M56 30l1 -5M65 30l-1 -5" ${S}/>`;  // bald
    if (hairKind === 5) { back = `<circle cx="60" cy="18" r="9" fill="${INK}" ${S}/>`;  // bun
      front = `<path d="M${60 - rx} 46 Q${60 - rx} 25 60 25 Q${60 + rx} 25 ${60 + rx} 46 Q66 32 52 36 Q46 38 ${60 - rx} 46 Z" fill="${INK}" ${S}/>`; }
    if (hairKind === 6) front = `<g fill="${INK}" ${S}>${[42, 50, 59, 68, 77].map((x, i) => `<circle cx="${x}" cy="${30 + (i % 2) * 3}" r="7"/>`).join("")}</g>`; // curly
    if (hairKind === 7) front = `<path d="M${60 - rx - 2} 42 Q${60 - rx} 18 60 18 Q${60 + rx} 18 ${60 + rx + 2} 42 Z" fill="${G2}" ${S}/><path d="M${60 - rx - 3} 42 H${60 + rx + 3}" stroke="${INK}" stroke-width="6" stroke-linecap="round"/><path d="M50 24v14M60 20v18M70 24v14" stroke="${INK}" stroke-width="1.6"/>`; // beanie
    if (hairKind === 8) front = `<path d="M${60 - rx} 44 Q${56 - rx} 20 62 21 Q${66 + rx} 23 ${60 + rx} 42 Q68 30 58 33 Q50 36 ${60 - rx} 44 Z" fill="#fff" ${S}/><path d="M50 30q6 -4 14 -2M54 26q8 -2 14 2" fill="none" stroke="${INK}" stroke-width="1.8"/>`; // white side part

    // face
    const jaw = face === 3 ? `<path d="M${60 - rx} 40 Q${60 - rx} ${cy + ry} 60 ${cy + ry} Q${60 + rx} ${cy + ry} ${60 + rx} 40 Q${60 + rx} ${cy - ry} 60 ${cy - ry} Q${60 - rx} ${cy - ry} ${60 - rx} 40 Z" fill="#fff" ${S}/>`
      : `<ellipse cx="60" cy="${cy}" rx="${rx}" ry="${ry}" fill="#fff" ${S}/>`;
    const ears = `<ellipse cx="${60 - rx}" cy="52" rx="4" ry="6" fill="#fff" ${S}/><ellipse cx="${60 + rx}" cy="52" rx="4" ry="6" fill="#fff" ${S}/>`;
    const eyes = face === 1
      ? `<path d="M50 50q3 -3 6 0M64 50q3 -3 6 0" fill="none" ${S}/>`
      : `<circle cx="53" cy="50" r="2" fill="${INK}"/><circle cx="67" cy="50" r="2" fill="${INK}"/>`;
    const brows = r(2) ? `<path d="M49 43l7 -1M64 42l7 1" ${S}/>` : `<path d="M49 42q4 -3 8 0M63 42q4 -3 8 0" fill="none" ${S}/>`;
    const specs = glasses ? `<circle cx="53" cy="50" r="6.5" fill="none" ${S}/><circle cx="67" cy="50" r="6.5" fill="none" ${S}/><path d="M59.5 50h1M46.5 49l-4 -1M73.5 49l4 -1" ${S}/>` : "";
    const nose = r(2) ? `<path d="M60 52q-4 7 1 8" fill="none" ${S}/>` : `<path d="M58 58q2 2 4 0" fill="none" ${S}/>`;
    const mouth = [`<path d="M53 63q7 6 14 0" fill="none" ${S}/>`, `<path d="M55 64h10" ${S}/>`, `<path d="M54 62q6 8 12 0z" fill="${INK}" ${S}/>`, `<path d="M55 64q5 -3 10 0" fill="none" ${S}/>`][r(4)];
    const facial = [
      `<path d="M52 61q8 -5 16 0q-8 3 -16 0z" fill="${INK}" ${S}/><path d="M58 68l2 7l2 -7z" fill="${INK}"/>`,        // mustache + goatee
      `<path d="M${60 - rx + 1} 52 Q${60 - rx + 2} ${cy + ry + 4} 60 ${cy + ry + 4} Q${60 + rx - 2} ${cy + ry + 4} ${60 + rx - 1} 52 Q70 66 60 64 Q50 66 ${60 - rx + 1} 52 Z" fill="${INK}" ${S}/>`, // beard
      `<g fill="${INK}">${Array.from({ length: 10 }, (_, i) => `<circle cx="${50 + (i % 5) * 5}" cy="${67 + (i >> 2) * 2}" r=".9"/>`).join("")}</g>`, // stubble
      "", "", "",
    ][fh];

    const HEAD = (inner) => `<g class="hd"><g transform="translate(60 76) scale(1.32) translate(-60 -76)">${inner}</g></g>`;
    const neck = `<path d="M53 70v14q7 5 14 0v-14" fill="#fff" ${S}/>`;
    const arm = pose === 0 ? `<g class="arm">${hands}</g>` : hands;
    // sticker edge: a white silhouette drawn first, moving with the same parts (cheaper than an SVG filter)
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -18 120 170" aria-hidden="true">
      <defs>${clips}</defs>
      <g class="out">${HEAD(back)}<path d="${body}"/>${neck}${HEAD(ears + jaw + front)}${arm}</g>
      ${HEAD(back)}${cloth}${over}${neck}
      ${HEAD(`${ears}${jaw}${front}<g class="ey">${eyes}</g>${brows}${specs}${nose}${facial}<g class="mo">${mouth}</g>`)}${arm}
    </svg>`;
    return svg.replace(/\s+/g, " ");  // inline SVG, so its parts can move
  }
  const PEOPLE = Array.from({ length: 36 }, (_, i) => figure(i * 7919 + 17));

  /* ---------- setup ---------- */
  const $ = (s) => root.querySelector(s);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const frozen = !!navigator.webdriver || reduced;
  let seed = frozen ? 11 : (Math.random() * 1e9) | 0;
  const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);

  const fx = $(".ch-fx"), g = fx.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2);
  const crowd = $(".ch-crowd"), tile = $(".ch-tile"), cbox = $(".ch-cbox"), clab = $(".ch-cbox .lab"), ctxt = $(".ch-cbox .txt");
  let W = 0, H = 0, SC = 1, BX = 0, BY = 0, TOP = 0, BH = 0;
  function measure() {
    const r = root.getBoundingClientRect();
    W = root.clientWidth; H = root.clientHeight; SC = Math.max(0.55, Math.min(1, W / 1280));
    fx.width = W * dpr; fx.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const b = tile.getBoundingClientRect(), c = crowd.getBoundingClientRect();
    BX = b.left - r.left + b.width / 2; BY = b.top - r.top + b.height / 2; TOP = c.top - r.top; BH = c.height;
  }
  measure();
  new ResizeObserver(() => { measure(); P.forEach((p) => size(p)); }).observe(root);

  const css = getComputedStyle(root);
  let AC = css.getPropertyValue("--ch-ac").trim() || "11,99,206";
  const COL = () => `rgb(${AC})`, al = (o) => `rgba(${AC},${o})`;
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => { AC = getComputedStyle(root).getPropertyValue("--ch-ac").trim() || AC; });

  /* ---------- the crowd ---------- */
  const P = [];
  const fade = (p) => p.depth >= 0.5 ? (p.depth < 0.75 ? `contrast(${(0.42 + 0.58 * p.depth).toFixed(2)}) brightness(${(1.3 - 0.3 * p.depth).toFixed(2)})` : "none") : `blur(${Math.max(0, (74 - p.t) * 0.04).toFixed(2)}px) contrast(${(0.42 + 0.58 * p.depth).toFixed(2)}) brightness(${(1.3 - 0.3 * p.depth).toFixed(2)}) opacity(${(0.5 + 0.5 * p.depth).toFixed(2)})`;
  function size(p) { p.w = (122 + (p.t - 31.8) * 2.15) * SC; p.h = p.w * 1.417; p.el.style.width = p.w.toFixed(1) + "px"; p.el.style.height = p.h.toFixed(1) + "px"; }
  function place(p, anywhere) {
    p.t = 31 + rnd() * 54; p.depth = (p.t - 31) / 54;
    p.dir = rnd() < 0.5 ? 1 : -1; p.speed = 108 / (14 + rnd() * 26); p.x = anywhere ? -4 + rnd() * 108 : p.dir > 0 ? -10 : 110;
    p.v = 1; p.state = "walk"; p.reached = false; p.ph = rnd() * 6.283; p.f = 1.5 + p.speed * 0.22; p.bob = 0; p.px = (p.x / 100) * W;
    p.el.className = "ch-p"; p.el.style.top = p.t.toFixed(2) + "%"; p.el.style.zIndex = p.t | 0; size(p);
    p.img.innerHTML = PEOPLE[(rnd() * PEOPLE.length) | 0]; p.img.style.filter = fade(p); p.img.style.transform = `scaleX(${p.dir})`;
    // each person moves on their own rhythm; people far back stay still (they are small and blurred)
    p.img.style.setProperty("--d", (2.2 + rnd() * 2).toFixed(2) + "s");
    p.img.style.setProperty("--dl", (-rnd() * 6).toFixed(2) + "s");
    p.el.classList.toggle("far", p.depth < 0.5);
  }
  const COUNT = W < 700 ? 22 : 38;
  for (let i = 0; i < COUNT; i++) {
    const el = document.createElement("div");
    el.innerHTML = '<div class="pe"><div class="hp"><div class="fig"></div><i class="ok"><svg viewBox="0 0 24 24"><path fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" d="M5 12.5l4.5 4.5L19 7.5"/></svg></i></div></div>';
    crowd.appendChild(el);
    const p = { el, pe: el.firstChild, hp: el.firstChild.firstChild, img: el.querySelector(".fig") };
    place(p, true); P.push(p);
  }
  const head = (p) => [p.px, TOP + (BH * p.t) / 100 - p.h / 2 + p.h * 0.35 + p.bob];

  /* ---------- bubbles, compose pill, effects ---------- */
  const S = [0, 1, 2].map(() => {
    const tip = document.createElement("div"); tip.className = "ch-tip"; tip.setAttribute("aria-hidden", "true");
    tip.innerHTML = '<div class="cen"><div class="tbox"></div></div>'; root.appendChild(tip);
    return { tip, cen: tip.querySelector(".cen"), box: tip.querySelector(".tbox"), p: null };
  });
  const slots = () => (W < 700 ? 1 : 3);  // one conversation at a time on phones
  const SPRING = "cubic-bezier(.3,1.6,.5,1)";
  const pop = (el, on) => {
    if (frozen) { el.style.transform = `scale(${on ? 1 : 0})`; el.style.opacity = on ? "1" : "0"; return; }
    el.animate(on ? [{ transform: "scale(0)", opacity: 0 }, { transform: "scale(1)", opacity: 1 }] : [{ transform: "scale(1)", opacity: 1 }, { transform: "scale(0)", opacity: 0 }],
      { duration: on ? 460 : 200, easing: on ? SPRING : "ease-in", fill: "forwards" });
  };
  const tag = (cls, txt) => `<span class="tg ${cls}">${txt}</span>`;
  const flip = (s) => {
    const d = s.d, set = () => { s.box.className = "tbox reply"; s.box.innerHTML = `${tag(d.rc, d.rtag)}“${d.reply}”`; };
    if (frozen) return set();
    s.box.animate([{ transform: "scale(1) rotateX(0)" }, { transform: "scale(1) rotateX(90deg)" }], { duration: 140, easing: "ease-in", fill: "forwards" })
      .finished.then(() => { set(); s.box.animate([{ transform: "scale(1) rotateX(-90deg)" }, { transform: "scale(1) rotateX(0)" }], { duration: 420, easing: SPRING, fill: "forwards" }); });
  };
  const hop = (p) => { if (!frozen) p.hp.animate([{ transform: "none" }, { transform: "translateY(-24px) scale(1.06)" }, { transform: "none" }], { duration: 600, easing: "cubic-bezier(.3,0,.3,1)" }); };
  const bump = (k) => { if (!frozen) tile.animate([{ transform: "scale(1)" }, { transform: `scale(${k})` }, { transform: "scale(1)" }], { duration: 450, easing: "cubic-bezier(.3,0,.2,1)" }); };
  const mark = (c) => { if (frozen) return; const e = $("." + c); e.classList.remove("hit"); void e.offsetWidth; e.classList.add("hit"); };

  let side = 1, di = 0, nextAt = 0.6, comp = null;
  function pick() {
    const act = S.filter((s) => s.p).map((s) => s.p.px), gap = Math.min(400, W * 0.32);
    const ok = (p) => {
      if (p.state !== "walk" || p.reached || p.t < 47) return false;
      const f = p.px + ((p.dir * p.speed) / 100) * W * 2.4;
      return p.px > W * 0.13 && p.px < W * 0.87 && f > W * 0.1 && f < W * 0.9 && Math.abs(p.px - BX) > 170 * SC && act.every((a) => Math.abs(a - p.px) > gap);
    };
    let c = P.filter(ok); const pref = c.filter((p) => (p.px - BX) * side > 0); if (pref.length) c = pref;
    if (!c.length) return null; side = -side; return c[(rnd() * c.length) | 0];
  }
  function start(now) {
    const s = S.find((x) => !x.p); if (!s || S.filter((x) => x.p).length >= slots()) { nextAt = now + 0.2; return; }
    const p = pick(); if (!p) { nextAt = now + 0.3; return; }
    s.p = p; s.d = REACHES[di++ % REACHES.length]; s.t0 = now; s.st = 0; s.ly = 0; nextAt = now + 2.4;
    p.state = "locked"; p.el.style.zIndex = 200; p.img.style.filter = "none"; p.img.style.transform = `scaleX(${p.dir}) scale(1.07)`;
  }

  /* a question card in flight (a speech bubble with "?") */
  function card(x, y, rot, sc) {
    g.save(); g.translate(x, y); g.rotate(rot); g.scale(sc, sc); g.globalAlpha = 1; g.setLineDash([]);
    g.shadowColor = al(0.55); g.shadowBlur = 16; g.fillStyle = "#fff"; g.strokeStyle = COL(); g.lineWidth = 2; g.lineJoin = "round";
    g.beginPath(); g.roundRect(-16, -12, 32, 22, 7); g.moveTo(-6, 10); g.lineTo(-10, 17); g.lineTo(0, 10); g.fill(); g.shadowBlur = 0; g.stroke();
    g.fillStyle = COL(); g.font = "700 15px Inter, system-ui, sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("?", 0, -0.5);
    g.restore();
  }

  function drawReach(s, a, now, hx, hy) {
    const p = s.p, P0 = [BX, BY], P1 = [(P0[0] + hx) / 2, Math.min(BY, hy) - (26 + Math.abs(hx - P0[0]) * 0.07)];
    const B = (u) => { const v = 1 - u; return [v * v * P0[0] + 2 * v * u * P1[0] + u * u * hx, v * v * P0[1] + 2 * v * u * P1[1] + u * u * hy]; };
    const seg = (u0, u1, n) => { g.beginPath(); for (let i = 0; i <= n; i++) { const q = B(u0 + ((u1 - u0) * i) / n); i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]); } g.stroke(); };
    g.strokeStyle = COL(); g.lineCap = "round";
    if (a < 3.75) { // focus ring locks onto the person
      const R = p.w * 0.27, k = Math.min(1, a / 0.5), e = 1 - Math.pow(1 - k, 3);
      g.save(); g.translate(hx, hy); g.rotate(now * 1.2); g.globalAlpha = 0.9 * k; g.lineWidth = 2; g.setLineDash([R * 0.5, R * 0.285]);
      g.beginPath(); g.arc(0, 0, R * (2.2 - 1.2 * e), 0, 6.2832); g.stroke(); g.restore();
    }
    if (a < 6.2) { // the thread
      g.save(); g.lineWidth = 1.2;
      if (a < 3.75) { g.globalAlpha = 0.55; g.setLineDash([3, 6]); g.lineDashOffset = -now * 24; seg(0, Math.min(1, a / 0.6), 28); }
      else { g.globalAlpha = 0.35 * Math.min(1, (6.2 - a) / 0.4); seg(0, 1, 28); }
      g.restore();
    }
    if (a >= 2.9 && a < 3.75) { // the question flies
      const u = ease((a - 2.9) / 0.85); g.save(); g.shadowColor = al(0.8); g.shadowBlur = 14;
      for (let i = 0; i < 14; i++) {
        const u1 = u - (0.46 * i) / 14, u0 = u - (0.46 * (i + 1)) / 14; if (u1 <= 0) break; const f = 1 - i / 14;
        g.globalAlpha = f * 0.2; g.lineWidth = 16 * f; seg(Math.max(0, u0), u1, 3); g.globalAlpha = f * 0.9; g.lineWidth = 5 * f + 1; seg(Math.max(0, u0), u1, 3);
      }
      g.restore(); const q = B(u), q2 = B(Math.min(1, u + 0.02)), dx = q2[0] - q[0];
      card(q[0], q[1], Math.atan2(q2[1] - q[1], Math.abs(dx) || 1e-6) * (dx >= 0 ? 1 : -1) * 0.5, Math.min(1, (a - 2.9) / 0.15));
    }
    if (a >= 3.75 && a < 4.4) { // it lands
      const k = (a - 3.75) / 0.65, e = 1 - Math.pow(1 - k, 3);
      g.save(); g.globalAlpha = 1 - k; g.lineWidth = 2.5; g.beginPath(); g.arc(hx, hy, p.w * 0.2 + e * p.w * 0.32, 0, 6.2832); g.stroke(); g.lineWidth = 2;
      for (let i = 0; i < 10; i++) { const an = (i / 10) * 6.2832 + s.t0, r0 = p.w * 0.3 + e * p.w * 0.22, r1 = r0 + 12 * (1 - k); g.beginPath(); g.moveTo(hx + Math.cos(an) * r0, hy + Math.sin(an) * r0); g.lineTo(hx + Math.cos(an) * r1, hy + Math.sin(an) * r1); g.stroke(); }
      g.restore();
    }
    if (a >= 5.3 && a < 6) { // the confirmed answer travels back into the brief
      const u = 1 - ease((a - 5.3) / 0.7); g.save();
      for (let i = 0; i < 8; i++) { const u0 = u + (0.22 * i) / 8, u1 = u + (0.22 * (i + 1)) / 8; if (u0 >= 1) break; g.globalAlpha = (1 - i / 8) * 0.7; g.lineWidth = 3 * (1 - i / 10); seg(u0, Math.min(1, u1), 3); }
      const q = B(u); g.globalAlpha = 1; g.shadowColor = al(0.8); g.shadowBlur = 12; g.fillStyle = COL(); g.beginPath(); g.arc(q[0], q[1], 6, 0, 6.2832); g.fill();
      g.shadowBlur = 0; g.fillStyle = "#fff"; g.beginPath(); g.arc(q[0], q[1], 2.4, 0, 6.2832); g.fill(); g.restore();
    }
  }

  let mx = 0, tmx = 0;
  root.addEventListener("pointermove", (e) => { tmx = (e.clientX - root.getBoundingClientRect().left) / W - 0.5; });
  function tick(now, dt, draw) {
    mx += (tmx - mx) * Math.min(1, dt * 4);
    for (const p of P) {
      const tv = p.state === "walk" ? 1 : p.state === "locked" ? 0.45 : 0; p.v += (tv - p.v) * Math.min(1, dt * 5);
      p.x += p.dir * p.speed * p.v * dt; if ((p.x > 111 || p.x < -11) && p.state === "walk") place(p, false);
      const s = Math.sin(now * Math.PI * p.f + p.ph); p.bob = -Math.abs(s) * (1.5 + 2.5 * p.depth) * p.v; p.px = (p.x / 100) * W - mx * p.depth * W * 0.02;
      if (draw) p.pe.style.transform = `translate3d(${(p.px - p.w / 2).toFixed(1)}px,${(-p.h / 2 + p.bob).toFixed(1)}px,0) rotate(${(s * 0.7 * p.v).toFixed(2)}deg)`;
    }
    if (now >= nextAt) start(now);
    if (draw) g.clearRect(0, 0, W, H);
    for (const s of S) {
      if (!s.p) continue; const a = now - s.t0, p = s.p, d = s.d;
      if (s.st < 1 && a >= 0.9) { s.st = 1; p.el.classList.add("talk"); s.box.className = "tbox"; s.box.innerHTML = `${tag(d.tc, d.tag)}“${d.ask}”`; pop(s.box, true); }
      if (s.st < 2 && a >= 1.8) { s.st = 2; comp = { d, t0: now, n: -1 }; clab.textContent = d.lab; ctxt.textContent = ""; pop(cbox, true); }
      if (s.st < 3 && a >= 2.9) { s.st = 3; p.el.classList.remove("talk"); p.el.classList.add("look"); if (comp && comp.d === d) { pop(cbox, false); comp = null; } bump(1.16); mark("m1"); }
      if (s.st < 4 && a >= 3.75) { s.st = 4; p.state = "read"; p.reached = true; p.img.style.filter = `drop-shadow(0 0 14px ${al(0.6)})`; hop(p); }
      if (s.st < 5 && a >= 4.45) { s.st = 5; p.el.classList.remove("look"); p.el.classList.add("nod"); flip(s); mark("m2"); }
      if (s.st < 6 && a >= 6) { s.st = 6; p.el.classList.remove("nod"); p.el.classList.add("talk"); bump(1.1); p.el.classList.add("done"); }
      if (s.st < 7 && a >= 6.7) { s.st = 7; p.el.classList.remove("talk"); pop(s.box, false); p.state = "walk"; p.el.style.zIndex = p.t | 0; p.img.style.transform = `scaleX(${p.dir})`; p.img.style.filter = `drop-shadow(0 0 8px ${al(0.4)})`; }
      if (a >= 7.1) { s.p = null; continue; }
      if (draw) {
        const [hx, hy] = head(p); s.hx = hx; s.ty = hy - p.h * 0.21 - 12;
        let lift = 0; for (const o of S) if (o !== s && o.p && o.t0 < s.t0 && Math.abs(o.hx - hx) < 350 && Math.abs(o.ty - s.ty) < 46) lift = -46;
        s.ly += (lift - s.ly) * Math.min(1, dt * 8); s.tip.style.transform = `translate(${hx.toFixed(1)}px,${(s.ty + s.ly).toFixed(1)}px)`;
        const half = s.box.offsetWidth / 2, shift = Math.min(0, W - 8 - (hx + half)) + Math.max(0, 8 - (hx - half));  // keep the bubble on screen
        if (Math.abs(shift - (s.shift || 0)) > 0.5) { s.shift = shift; s.cen.style.marginLeft = shift.toFixed(1) + "px"; s.box.style.setProperty("--ax", `${(half - shift).toFixed(1)}px`); }
        drawReach(s, a, now, hx, hy);
      }
    }
    if (comp) { const L = comp.d.line, n = Math.ceil(Math.min(1, (now - comp.t0) / 0.8) * L.length); if (n !== comp.n) { comp.n = n; ctxt.textContent = L.slice(0, n); } }
  }

  if (frozen) { // reduced motion and screenshots: run until a question is in the air, then hold that frame
    let i = 0;
    for (; i < 1500; i++) { tick(i / 60, 1 / 60, false); if (i > 420 && S.filter((s) => s.p).length > 1 && S.some((s) => s.p && i / 60 - s.t0 > 3.32 && i / 60 - s.t0 < 3.4)) break; }
    tick(i / 60, 0, true); $(".m1").classList.add("lit");
    root.classList.add("ready");
    return;
  }
  root.classList.add("ready", "play");
  let raf = 0, last = performance.now(), now = 0, visible = true;
  const loop = (ms) => {
    const dt = Math.min(0.25, Math.max(0, (ms - last) / 1000)); last = ms; now += dt; tick(now, dt, true);
    raf = visible && !document.hidden ? requestAnimationFrame(loop) : 0;
  };
  const resume = () => { if (!raf && visible && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(loop); } };
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; resume(); }, { threshold: 0.05 }).observe(root);
  document.addEventListener("visibilitychange", resume);
  raf = requestAnimationFrame(loop);
})();
