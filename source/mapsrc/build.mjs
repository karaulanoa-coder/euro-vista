import fs from "fs";
import * as d3 from "d3-geo";
import * as topo from "topojson-client";
import * as simp from "topojson-simplify";

const world = JSON.parse(fs.readFileSync("node_modules/world-atlas/countries-50m.json"));
const pre = simp.presimplify(world);
const simple = simp.simplify(pre, simp.quantile(pre, 0.25));
const countries = topo.feature(simple, simple.objects.countries);
const W = 1000, H = 760;

const box = { type: "Polygon", coordinates: [[[-9, 36], [28, 36], [28, 58], [-9, 58], [-9, 36]].reverse()] };
const proj = d3.geoConicConformal().parallels([40, 58]).rotate([-10, 0]).fitExtent([[40, 40], [W - 40, H - 40]], box);
proj.clipExtent([[-260, -260], [W + 260, H + 260]]);

// pseudo-3D tilt of the map plane
const A = 38 * Math.PI / 180, D = 1500, cx = W / 2, cy = H / 2;
const tiltPt = (x, y) => {
  const dy = y - cy, Y = dy * Math.cos(A), Z = dy * Math.sin(A);
  const s = D / (D + Z);
  return [cx + (x - cx) * s, cy + Y * s];
};
const tilt = d3.geoTransform({ point(x, y) { const p = tiltPt(x, y); this.stream.point(p[0], p[1]); } });
const path = d3.geoPath({ stream: s => proj.stream(tilt.stream(s)) }).digits(1);
const P = ll => { const p = proj(ll); return tiltPt(p[0], p[1]); };

const DE = "276";
const others = countries.features.filter(f => f.id !== DE);
const de = countries.features.find(f => f.id === DE);
const land = others.map(f => path(f)).filter(Boolean).join("");
const deP = path(de);

// approximate outline of Baden-Württemberg
const bw = { type: "Polygon", coordinates: [[
  [7.51, 47.59], [8.2, 47.6], [8.6, 47.66], [9.0, 47.68], [9.55, 47.53], [10.1, 47.67], [10.2, 47.95],
  [10.05, 48.35], [10.4, 48.6], [10.48, 48.95], [10.18, 49.3], [9.9, 49.55], [9.6, 49.77], [9.35, 49.65],
  [9.1, 49.55], [8.9, 49.5], [8.6, 49.6], [8.45, 49.45], [8.35, 49.1], [8.22, 48.97], [7.95, 48.72],
  [7.75, 48.45], [7.6, 48.1], [7.55, 47.8], [7.51, 47.59]
].reverse()] };
const bwP = path(bw);

const grat = path(d3.geoGraticule().step([5, 5])());

const home = P([9.18, 48.78]);
const LANG = process.argv[2] || "ru";
const UA = {"Вена":"Відень","Венеция":"Венеція"};
const cities = [
  ["Париж", [2.35, 48.86], "l"], ["Амстердам", [4.9, 52.37], "l"], ["Прага", [14.42, 50.08], "r"],
  ["Вена", [16.37, 48.21], "r"], ["Будапешт", [19.04, 47.5], "r"], ["Венеция", [12.33, 45.44], "r"],
  ["Рим", [12.5, 41.9], "r"], ["Барселона", [2.17, 41.39], "l"], ["Копенгаген", [12.57, 55.68], "r"]
];

let arcs = "", shadows = "", pins = "", labels = "", flows = "", runners = "";
cities.forEach(([nm, ll, side], i) => { let name = nm;
  const [x, y] = P(ll);
  const mx = (home[0] + x) / 2, my = (home[1] + y) / 2;
  const d = Math.hypot(x - home[0], y - home[1]);
  const lift = Math.min(170, 40 + d * 0.42);
  shadows += `<path d="M${home[0].toFixed(1)} ${home[1].toFixed(1)} Q${mx.toFixed(1)} ${(my + 6).toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}" class="sh"/>`;
  const dA = `M${home[0].toFixed(1)} ${home[1].toFixed(1)} Q${mx.toFixed(1)} ${(my - lift).toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`;
  const dur = (2.6 + d / 260).toFixed(2), beg = (2.2 + i * 0.45).toFixed(2);
  arcs += `<path id="r${i}" d="${dA}" pathLength="1" class="arc" style="--i:${i}"/>`;
  flows += `<path d="${dA}" pathLength="1" class="flow" style="--i:${i};--d:${dur}s"/>`;
  runners += `<circle r="3.4" class="runner" opacity="0"><set attributeName="opacity" to="1" begin="${beg}s"/><animateMotion dur="${dur}s" begin="${beg}s" repeatCount="indefinite"><mpath href="#r${i}"/></animateMotion></circle>`;
  pins += `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"><g class="pin" style="--i:${i}"><ellipse rx="7" ry="2.6" class="pin-sh"/><path d="M0 0 V-14" class="pin-st"/><circle cy="-17" r="5.5" class="pin-hd"/><circle cx="-1.6" cy="-18.6" r="1.6" class="pin-hl"/></g></g>`;
  name = LANG === "uk" ? (UA[name] || name) : name;
  const tx = side === "l" ? x - 12 : x + 12, anchor = side === "l" ? "end" : "start";
  labels += `<text x="${tx.toFixed(1)}" y="${(y - 12).toFixed(1)}" text-anchor="${anchor}" class="lbl" style="--i:${i}">${name}</text>`;
});

const [hx, hy] = home;
const svg = `<svg class="map3d" viewBox="0 30 ${W} ${H - 60}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="${LANG === "uk" ? "Карта Європи: маршрути поїздок EuroVista з Баден-Вюртемберга до Парижа, Амстердама, Праги, Відня, Будапешта, Венеції, Рима, Барселони та Копенгагена" : "Карта Европы: маршруты поездок EuroVista из Баден-Вюртемберга в Париж, Амстердам, Прагу, Вену, Будапешт, Венецию, Рим, Барселону и Копенгаген"}">
<defs>
<radialGradient id="sea" cx="52%" cy="45%" r="75%"><stop offset="0" stop-color="#21466B"/><stop offset=".6" stop-color="#17324D"/><stop offset="1" stop-color="#0C1C2C"/></radialGradient>
<linearGradient id="landTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F8FC"/><stop offset="1" stop-color="#D6E3F0"/></linearGradient>
<linearGradient id="deTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D3E4F5"/><stop offset="1" stop-color="#A9C7E6"/></linearGradient>
<linearGradient id="arcG" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#F2B632"/><stop offset="1" stop-color="#FFE29A"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#F2B632" stop-opacity=".55"/><stop offset="1" stop-color="#F2B632" stop-opacity="0"/></radialGradient>
<path id="L" d="${land}"/><path id="G" d="${deP}"/>
</defs>
<rect x="-50" y="-50" width="${W + 100}" height="${H + 100}" fill="url(#sea)"/>
<path d="${grat}" class="grat"/>
<g class="side"><use href="#L"/><use href="#G"/></g>
<g class="top"><use href="#L" fill="url(#landTop)"/><use href="#G" fill="url(#deTop)"/></g>
<path d="${bwP}" transform="translate(0 7)" fill="#B9860F"/>
<path d="${bwP}" class="bw"/>
<g class="shadows">${shadows}</g>
<circle cx="${hx.toFixed(1)}" cy="${hy.toFixed(1)}" r="46" fill="url(#glow)"/>
<g class="arcs">${arcs}</g>
<g class="flows">${flows}</g>
<g class="runners">${runners}</g>
<g class="pins">${pins}</g>
<g class="home" transform="translate(${hx.toFixed(1)} ${hy.toFixed(1)})"><circle r="11" class="ring"/><circle r="7" class="dot"/><circle r="2.6" fill="#17324D"/></g>
<g class="labels">${labels}</g>
<g class="homelbl" transform="translate(${(hx + 16).toFixed(1)} ${(hy + 30).toFixed(1)})"><rect x="0" y="-17" width="176" height="26" rx="13"/><text x="13" y="1">Баден-Вюртемберг</text></g>
</svg>`;
fs.writeFileSync(`map.${LANG}.svg`, svg);
console.log("bytes", svg.length, "home", home.map(Math.round));
