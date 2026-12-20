let firstRun = true;
try {
  firstRun = !localStorage.getItem("cpns11");
} catch {}
const modules = {
  overview: "Decision Overview",
  screener: "Formasi Screener",
  focus: "Formasi Detail",
  analytics: "Risk Analytics",
  prodi: "Prodi Intelligence",
  historical: "Historical Research",
  strategy: "Strategic Competition",
  data: "Data Center",
  settings: "Model Settings",
  method: "Methodology",
};
function menu() {
  document.body.classList.toggle(innerWidth < 1000 ? "expanded" : "compact");
}
function initWorkspace() {
  const icons = ["⊞", "☷", "▤", "◫", "◇", "◷", "⇄", "▱", "◎", "ⓘ"];
  $("nav").innerHTML = Object.entries(modules)
    .map(
      ([id, name], i) =>
        (i === 0
          ? "<small>WORKSPACE</small>"
          : i === 4
            ? "<small>RESEARCH</small>"
            : i === 7
              ? "<small>SYSTEM</small>"
              : "") +
        `<button data-tab="${id}" onclick="show('${id}')"><i>${icons[i]}</i>${name}</button>`,
    )
    .join("");
  $("bottom").innerHTML =
    ["Ringkasan", "Screener", "Detail", "Risiko"]
      .map(
        (name, i) =>
          `<button data-tab="${Object.keys(modules)[i]}" onclick="show(this.dataset.tab)">${name}</button>`,
      )
      .join("") + '<button onclick="menu()">Menu</button>';
  $("filters").open = innerWidth > 720;
}
function show(id, reset = true) {
  document
    .querySelectorAll("main section")
    .forEach(
      (e) =>
        (e.hidden = e.id !== id && !(id === "overview" && e.id === "screener")),
    );
  document
    .querySelectorAll("[data-tab]")
    .forEach((e) => e.classList.toggle("active", e.dataset.tab === id));
  $("title").textContent =
    modules[id] ||
    (id === "national" ? "National Monitor" : "Cakupan simulasi");
  if (id === "historical") historyUI();
  if (id === "prodi") prodiUI();
  if (id === "analytics") visuals();
  document.body.classList.remove?.("expanded");
  if (reset) globalThis.scrollTo?.(0, 0);
}
function pick(id) {
  detail(id);
  show("focus");
}
function render(reset = true) {
  if (reset) page = 0;
  const ranked = [...results].sort((a, b) => b.robust - a.robust),
    t = ranked[0],
    active = activeRows();
  $("cards").innerHTML = [
    ["Skor SKD", config.twk + config.tiu + config.tkp + " / 550"],
    ["Formasi aktif", fmt(active.length)],
    ["Total kuota", fmt(active.reduce((s, r) => s + r.q, 0))],
    ["Dokumen 2024", HISTORY.documents_read + " / " + HISTORY.documents_total],
  ]
    .map(([n, v]) => `<div class="card"><small>${n}</small><b>${v}</b></div>`)
    .join("");
  $("highlight").innerHTML = t
    ? `<article class="panel lead"><div class="line"><em>01　/　ROBUST TERTINGGI</em><small>#${t.id}</small></div><h2>${esc(t.job)}</h2><small>${esc(t.inst)} · ${esc(t.unit.split("|").at(-1))}</small><div class="metrics">${[
        ["Robust", t.robust],
        ["Peluang", t.p],
        ["Stres", t.worst],
      ]
        .map(([n, v]) => `<span><small>${n}</small><b>${pct(v)}</b></span>`)
        .join(
          "",
        )}</div><button onclick="pick(${t.id})">Detail formasi →</button> <small>Estimasi model</small></article>` +
      plot(representatives(ranked), "range")
    : "";
  if (!t) {
    $("viz").textContent = $("distribution").textContent =
      "Menunggu hasil simulasi.";
  }
  const q = $("search").value.trim().toLowerCase(),
    f = $("filter").value,
    k = $("sort").value;
  const list = results
    .filter(
      (r) =>
        (!f || r.inst === f) &&
        (!$("watchOnly").checked || watch.includes(r.id)) &&
        [r.job, r.unit, r.inst].join(" ").toLowerCase().includes(q),
    )
    .sort((a, b) => (k === "ratio" ? a.n / a.q - b.n / b.q : b[k] - a[k]));
  const pages = Math.max(1, Math.ceil(list.length / 15));
  page = Math.min(page, pages - 1);
  $("ranking").innerHTML =
    list
      .slice(page * 15, page * 15 + 15)
      .map(
        (
          r,
          i,
        ) => `<tr class="pick ${r.id === selected ? "selected" : ""}" onclick="pick(${r.id})">
<td>${page * 15 + i + 1}</td><td><button class="job" onclick="event.stopPropagation();pick(${r.id})">${esc(r.job)}</button><br><small>#${r.id} · ${esc(r.inst)} · ${esc(r.unit.split("|").at(-1))}</small></td>
<td data-label="Kuota">${r.q}</td><td>${fmt(r.n)}<br><small>${(r.n / r.q).toFixed(1)}×</small></td>
<td data-label="Robust">${pct(r.robust)}</td><td data-label="Peluang" class="teal">${pct(r.p)}<div class="bar"><i style="width:${100 * r.p}%"></i></div></td>
<td><button aria-label="Watchlist #${r.id}" aria-pressed="${watch.includes(r.id)}" onclick="event.stopPropagation();toggleWatch(${r.id})">${watch.includes(r.id) ? "★" : "☆"}</button></td></tr>`,
      )
      .join("") ||
    `<tr><td colspan="7">${t ? "Tidak ada hasil. Periksa pencarian, instansi atau watchlist." : "Belum ada hasil. Lihat status simulasi di atas."}</td></tr>`;
  $("pages").textContent = `${page + 1} / ${pages} · ${list.length} formasi`;
}
function inspectRow(r) {
  $("distribution").innerHTML =
    plot([r], "box") +
    plot([r], "stress") +
    `<div class="panel"><h2>Sumber formasi</h2>${esc(r.origin || r.dataset)} · #${r.id}<p>Jumlah pelamar · ${r.source === "Override" ? "Override pengguna" : r.source}</p><small>Robust ${pct(r.robust)} · CVaR 10% ${pct(r.tail)}</small></div>`;
}
function plot(items, type) {
  const [name, caption] = {
    range: [
      "Rentang peluang",
      "P10–P90 dan median · sampel merata dari peringkat pertama hingga terakhir.",
    ],
    box: [
      "Probability distribution",
      "Garis P10–P90 · kotak P25–P75 · putih P50.",
    ],
    stress: [
      "Stress testing",
      "Teal untuk baseline · jingga untuk stres dengan persaingan lebih ketat.",
    ],
    front: [
      "Efficient frontier",
      "Kiri atas lebih baik. Garis menghubungkan pilihan yang tidak didominasi.",
    ],
  }[type];
  const front = type === "front",
    height = front ? 216 : items.length * 27 + 40;
  const x = (v) => 66 + v * 268,
    y = (v) => 170 - v * 150,
    spread = (r) => r.p90 - r.p10;
  let body = [0, 0.25, 0.5, 0.75, 1]
    .map(
      (v) =>
        `<path d="M${x(v)} 8V${height - 35}" stroke="#394147"/><text x="${x(v)}" y="${height - 20}" text-anchor="middle">${v * 100}%</text>`,
    )
    .join("");
  if (front) {
    let best = -1;
    const points = [...items]
      .sort((a, b) => spread(a) - spread(b) || b.p - a.p)
      .filter((r) => {
        if (r.p <= best) return false;
        best = r.p;
        return true;
      });
    body += `<polyline fill="none" stroke="white" points="${points.map((r) => x(spread(r)) + "," + y(r.p)).join(" ")}"/>`;
    for (let v of [0, 0.5, 1])
      body += `<text x="25" y="${y(v)}">${v * 100}%</text>`;
  }
  body += items
    .map((r, i) => {
      const cy = 18 + i * 27,
        tip = esc(
          "#" +
            r.id +
            " " +
            r.job +
            " · " +
            r.inst +
            " · " +
            ["p10", "p25", "p50", "p75", "p90", "p", "worst"]
              .map((k) => k + " " + pct(r[k]))
              .join(" / "),
        );
      let mark = front
        ? `<circle cx="${x(spread(r))}" cy="${y(r.p)}" r="3" opacity=".72"/>`
        : `<text x="2" y="${cy + 4}">#${r.id}</text>` +
          (type === "stress"
            ? `<path stroke="#58d4c3" stroke-width="6" d="M66 ${cy - 4}H${x(r.p)}"/><path stroke="#efb367" stroke-width="6" d="M66 ${cy + 4}H${x(r.worst)}"/>`
            : `<path stroke="#58d4c3" stroke-width="3" d="M${x(r.p10)} ${cy}H${x(r.p90)}"/>` +
              (type === "box"
                ? `<rect x="${x(r.p25)}" y="${cy - 7}" width="${x(r.p75) - x(r.p25)}" height="14"/><path stroke="white" stroke-width="2" d="M${x(r.p50)} ${cy - 9}v18"/>`
                : `<circle cx="${x(r.p50)}" cy="${cy}" r="5" stroke="#111"/>`));
      return `<g onclick="pick(${r.id})"><title>${tip}</title>${mark}</g>`;
    })
    .join("");
  return `<div class="panel"><div class="line"><h2>${name}</h2><small>Simulasi</small></div><svg class="chart" viewBox="0 0 354 ${height}">${body}<text x="192" y="${height - 3}" text-anchor="middle">${front ? "Rentang P90 − P10" : "Peluang per formasi"}</text>${front ? '<text transform="translate(14 131) rotate(-90)">Peluang</text>' : ""}</svg><small>${caption}</small></div>`;
}
function visuals() {
  const ranked = [...results].sort((a, b) => b.robust - a.robust);
  const top =
    $("comparison").value === "best"
      ? ranked.slice(0, 5)
      : representatives(ranked);
  $("viz").innerHTML = top.length
    ? plot(top, "box") +
      plot(top, "stress") +
      plot(results, "front") +
      `<div class="panel"><h2>CVaR 10%</h2><small>Rata-rata peluang pada 10% skenario terendah.</small>${top.map((r) => `<p>#${r.id} · ${esc(r.job)} <b class="teal">${pct(r.tail)}</b></p>`).join("")}</div>`
    : "Menunggu simulasi.";
}

// Include both ends of the ranking even when leaders are tied near 100%.
function representatives(ranked) {
  if (ranked.length <= 5) return ranked;
  return [0, 1, 2, 3, 4].map(
    (i) => ranked[Math.round((i * (ranked.length - 1)) / 4)],
  );
}
