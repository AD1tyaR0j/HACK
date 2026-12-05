"use strict";
// Shared hand-drawn art for the whole site: characters (also used by the landing hero) and ink icons.
(() => {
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

/* ---------- hand-drawn icons (ink line art, slightly wobbly) ---------- */
const ICONS = {
  pages: `<path d="M14 10 l30 -2 l2 40 l-30 2z" fill="#fff"/><path d="M20 16 l30 -2 l2 40 l-30 2z" fill="#fff"/><path d="M26 22h20M26 30h22M26 38h14" />`,
  people: `<circle cx="22" cy="20" r="7" fill="#fff"/><path d="M10 48 q2 -16 12 -16 q10 0 12 16" fill="#fff"/><circle cx="42" cy="18" r="6" fill="#ffe066"/><path d="M32 46 q2 -14 10 -14 q9 0 11 14" fill="#ffe066"/>`,
  clock: `<circle cx="32" cy="32" r="20" fill="#fff"/><path d="M32 18v14l9 6"/><path d="M14 12l-4 -4M50 12l4 -4"/>`,
  check: `<path d="M12 14h32l6 6v30h-38z" fill="#fff"/><path d="M20 34l7 7l14 -16" stroke-width="3.4"/>`,
  chat: `<path d="M10 14h40q4 0 4 4v18q0 4 -4 4h-22l-10 8v-8h-8q-4 0 -4 -4v-18q0 -4 4 -4z" fill="#fff"/><path d="M18 24h26M18 31h16"/>`,
  lens: `<circle cx="27" cy="27" r="14" fill="#a5d8ff"/><path d="M37 37l13 13" stroke-width="5"/><path d="M21 24q3 -5 8 -5"/>`,
  plane: `<path d="M8 32l46 -20l-14 42l-10 -14z" fill="#fff"/><path d="M30 40l24 -28"/>`,
  quote: `<path d="M12 18h40v26h-24l-10 8v-8h-6z" fill="#fff"/><path d="M22 28q-3 6 2 8M34 28q-3 6 2 8" />`,
  doc: `<path d="M16 8h24l10 10v38h-34z" fill="#fff"/><path d="M40 8v10h10M22 28h22M22 36h22M22 44h12"/>`,
  shield: `<path d="M32 8l20 8v14q0 16 -20 26q-20 -10 -20 -26v-14z" fill="#fff"/><path d="M24 32l6 6l12 -12" stroke-width="3.4"/>`,
  highlight: `<path d="M10 40h40" stroke="#ffe066" stroke-width="12"/><path d="M14 20h36M14 30h28M14 40h32"/>`,
  tag: `<path d="M10 30l18 -18h22v22l-18 18z" fill="#fff"/><circle cx="42" cy="20" r="3"/>`,
  alert: `<path d="M32 10l24 42h-48z" fill="#ffe066"/><path d="M32 26v12M32 45v1"/>`,
  edit: `<path d="M12 50l4 -14l28 -28l10 10l-28 28z" fill="#fff"/><path d="M38 14l10 10"/>`,
  list: `<path d="M12 10h40v44h-40z" fill="#fff"/><path d="M18 22l3 3l5 -6M30 22h16M18 34l3 3l5 -6M30 34h16M18 46h6M30 46h12"/>`,
  ask: `<path d="M8 14h44q4 0 4 4v20q0 4 -4 4h-12l-8 10l-4 -10h-20q-4 0 -4 -4v-20q0 -4 4 -4z" fill="#d0bfff"/><path d="M26 22q2 -6 8 -4q6 2 2 8q-4 3 -4 6M32 36v1"/>`,
  arrow: `<path d="M6 34 q20 -22 46 -6" fill="none"/><path d="M44 20l9 8l-11 3" fill="none"/>`,
};
function icon(name, size = 56) {
  return `<svg class="dd-icon" viewBox="0 0 64 64" width="${size}" height="${size}" aria-hidden="true" fill="none" stroke="#18181b" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ""}</svg>`;
}

// <span data-doodle="person" data-seed="12"></span>  and  <span data-doodle="icon" data-icon="clock"></span>
function hydrate(root = document) {
  root.querySelectorAll("[data-doodle]").forEach((el) => {
    if (el.dataset.done) return;
    el.dataset.done = "1";
    if (el.dataset.doodle === "person") el.innerHTML = figure(Number(el.dataset.seed || 1) * 7919 + 17);
    else el.innerHTML = icon(el.dataset.icon, Number(el.dataset.size || 56));
  });
}
window.SLDoodle = { figure, icon, hydrate };
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => hydrate());
else hydrate();
})();
