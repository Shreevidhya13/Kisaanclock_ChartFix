let META, ME, PLAN = null, SEL = null, LASTSELL = null, LASTTASK = null;
const chosen = (selectId, otherId) => $(selectId).value === "__other__" ? $(otherId).value.trim() : $(selectId).value;
const ctx = () => ({ district: chosen("#c-district", "#c-district-other"), taluk: chosen("#c-taluk", "#c-taluk-other"), crop: chosen("#c-crop", "#c-crop-other"), acres: +$("#c-acres").value || 1 });
function toggleOther(select, input) { const show = $(select).value === "__other__"; $(input).classList.toggle("hidden", !show); if (show) $(input).focus(); }
const fmtDate = iso => new Date(iso + "T00:00:00").toLocaleDateString(LANG === "kn" ? "kn-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric" });
const cropLabel = n => { const c = META.crops.find(x => x.name === n); return LANG === "kn" && c && c.name_kn ? c.name_kn : n; };
const tag = (txt, cls) => `<span class="badge ${cls || ""}">${esc(txt)}</span>`;

/* ---------- boot ---------- */
(async function init() {
  if (!localStorage.getItem(TOKEN_KEY)) return location.href = "./";
  try { ME = (await api("/api/user/me")).user; META = await api("/api/meta"); } catch (e) { return toast(e.message, true); }
  applyI18n();
  $("#who").textContent = ME.name.split(" ")[0];
  $("#today").textContent = new Date().toLocaleDateString(LANG === "kn" ? "kn-IN" : "en-IN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  $("#c-district").innerHTML = META.districts.map(d => `<option value="${esc(d.name)}">${esc(LANG === "kn" && d.name_kn ? d.name_kn : d.name)}</option>`).join("") + `<option value="__other__">${t("other")}</option>`;
  if (ME.district) $("#c-district").value = ME.district;
  fillTaluks(); if (ME.taluk) $("#c-taluk").value = ME.taluk;
  fillCrops(); renderCtxWarn(); fillMandis();
  $("#t-date").value = new Date().toISOString().slice(0, 10);
  chatSay("bot", LANG === "kn" ? "ನಮಸ್ಕಾರ! ಬಿತ್ತನೆ ಸಮಯ ಮತ್ತು ಮಾರಾಟದ ಬಗ್ಗೆ ಕೇಳಿ." : "Hi! Ask me about sowing time, glut risk or selling. For pests and chemical doses I will point you to a KVK.");
  loadWeather(); loadPlans();
})();

function fillTaluks() {
  const previous = $("#c-taluk").value;
  const d = META.districts.find(x => x.name === $("#c-district").value);
  $("#c-taluk").innerHTML = (d ? d.taluks : []).map(x => `<option>${esc(x)}</option>`).join("") + `<option value="__other__">${t("other")}</option>`;
  if (previous && [...$("#c-taluk").options].some(o => o.value === previous)) $("#c-taluk").value = previous;
}
function fillCrops() {
  const d = $("#c-district").value, cur = $("#c-crop").value;
  const has = new Set(META.series.filter(s => s.district === d).map(s => s.crop));
  // Keep every crop selectable. A dot indicates that historical mandi data exists.
  $("#c-crop").innerHTML = META.crops.map(c => `<option value="${esc(c.name)}">${esc(cropLabel(c.name))}${has.has(c.name) ? " ●" : ""}</option>`).join("") + `<option value="__other__">${t("other")}</option>`;
  $("#c-crop").value = cur && META.crops.some(c => c.name === cur) ? cur : (META.crops[0]?.name || "");
}
function renderCtxWarn() {
  const { district, crop } = ctx();
  const ok = META.series.some(s => s.district === district && s.crop === crop);
  const w = $("#ctx-warn");
  w.classList.toggle("hidden", ok);
  if (!ok) {
    const combos = [...new Set(META.series.map(s => `${s.crop} – ${s.district}`))].join(", ");
    w.textContent = LANG === "kn"
      ? `${district} ಜಿಲ್ಲೆಯಲ್ಲಿ ${crop} ಬೆಳೆಗೆ ಬೆಲೆ ಇತಿಹಾಸವಿಲ್ಲ. ● ಗುರುತು ಇರುವ ಬೆಳೆಗಳಿಗೆ ಮಾತ್ರ ಇಲ್ಲಿ ಐತಿಹಾಸಿಕ ದಾಖಲೆಗಳಿವೆ. ಲಭ್ಯ ದಾಖಲೆಗಳು: ${combos}.`
      : `No historical market-price records are available for ${crop} in ${district}. Crops marked ● have records for this district. Available records: ${combos}.`;
  }
}
$("#c-district").onchange = () => { toggleOther("#c-district", "#c-district-other"); fillTaluks(); fillCrops(); toggleOther("#c-taluk", "#c-taluk-other"); toggleOther("#c-crop", "#c-crop-other"); renderCtxWarn(); fillMandis(); loadWeather(); };
$("#c-taluk").onchange = () => toggleOther("#c-taluk", "#c-taluk-other");
$("#c-crop").onchange = () => { toggleOther("#c-crop", "#c-crop-other"); renderCtxWarn(); fillMandis(); };
["#c-district-other","#c-taluk-other","#c-crop-other"].forEach(id => $(id).addEventListener("input", () => { renderCtxWarn(); fillMandis(); }));
$("#logout").onclick = () => { localStorage.removeItem(TOKEN_KEY); location.href = "./"; };
$("#nav").onclick = e => {
  const b = e.target.closest("button"); if (!b) return;
  $$("#nav button").forEach(x => x.classList.toggle("on", x === b));
  $$("main section").forEach(s => s.classList.toggle("hidden", s.id !== "tab-" + b.dataset.tab));
  if (b.dataset.tab === "plans") loadPlans();
  window.scrollTo({ top: 0, behavior: "smooth" });
};
window.onLangChange = () => {
  if (!META) return;
  fillTaluks();
  fillCrops();
  fillMandis();
  if (PLAN) runPlanner().catch(e => toast(e.message, true));
  if (LASTSELL) runSell();
  if (LASTTASK) runTasks();
  loadPlans();
  loadWeather();
  if (document.querySelector("#tab-store") && !document.querySelector("#tab-store").classList.contains("hidden")) {
    if (typeof loadShopItems === "function") loadShopItems().catch(e => toast(e.message, true));
    if (typeof loadShopRequests === "function") loadShopRequests().catch(e => toast(e.message, true));
  }
  if (document.querySelector("#tab-market") && !document.querySelector("#tab-market").classList.contains("hidden")) loadMarket().catch(e => toast(e.message, true));
};

/* ---------- 1. planner ---------- */
$("#run-planner").onclick = e => withBusy(e.currentTarget, runPlanner);
async function runPlanner() {
  const c = ctx();
  PLAN = await api(`/api/user/planner?crop=${encodeURIComponent(c.crop)}&district=${encodeURIComponent(c.district)}&acres=${c.acres}&lang=${LANG}`);
  if (!SEL || !PLAN.weeks.some(w => w.sow_week === SEL)) SEL = PLAN.best.sow_week;
  renderPlanner();
}
function renderPlanner() {
  const p = PLAN, b = p.best, sel = p.weeks[SEL - 1];
  if (p.no_price_history) {
    const selected = sel || b;
    $("#planner-out").innerHTML = `
      <div class="banner warn">${LANG === "kn" ? "ಈ ಜಿಲ್ಲೆ ಮತ್ತು ಬೆಳೆಗೆ ಐತಿಹಾಸಿಕ ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ದಾಖಲೆಗಳಿಲ್ಲ. ಆದ್ದರಿಂದ ಬೆಲೆ ಅಥವಾ ಆದಾಯದ ಅಂದಾಜು ತೋರಿಸಲಾಗುವುದಿಲ್ಲ." : "No historical market-price records exist for this district and crop. Price and income estimates are therefore unavailable."}</div>
      <div class="grid g3" style="margin-top:1rem">
        <div class="stat"><div class="k">${t("crop")}</div><div class="v">${esc(cropLabel(p.crop))}</div></div>
        <div class="stat"><div class="k">${t("district")}</div><div class="v">${esc(p.district)}</div></div>
        <div class="stat"><div class="k">${t("harvest_window")}</div><div class="v">${fmtDate(selected.harvest_date)}</div><div class="s">${p.duration_days} ${t("days")}</div></div>
      </div>
      <div class="card" style="margin-top:1rem;background:var(--surface-2)">
        <div class="field"><label>${t("pick_week")}</label><select id="week-pick">${p.weeks.map(w => `<option value="${w.sow_week}" ${w.sow_week === SEL ? "selected" : ""}>${t("week")} ${w.sow_week} · ${fmtDate(w.sow_date)} → ${fmtDate(w.harvest_date)}</option>`).join("")}</select></div>
        <p class="small muted">${LANG === "kn" ? "ಇದು ಬೆಳೆಯ ಅವಧಿಯನ್ನು ಆಧರಿಸಿದ ಯೋಜನಾ ದಿನಾಂಕ; ಸ್ಥಳೀಯ ಕೃಷಿ ಸಲಹೆಯೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ." : "This is a duration-based planning date, not a market-price forecast. Confirm the crop duration with local agricultural guidance."}</p>
        <button class="btn gold" id="save-plan">💾 ${t("save_plan")}</button>
      </div>`;
    $("#week-pick").onchange = e => { SEL = +e.target.value; renderPlanner(); };
    $("#save-plan").onclick = e => withBusy(e.currentTarget, async () => {
      const c = ctx();
      await api("/api/user/plans", { method: "POST", body: { crop: c.crop, district: c.district, sow_date: selected.sow_date, acres: c.acres } });
      toast(LANG === "kn" ? "✔ ಯೋಜನೆ ಉಳಿಸಲಾಗಿದೆ" : "✔ Plan saved"); loadPlans();
    });
    return;
  }
  const estNote = p.data_source && p.data_source !== "district" ? `<div class="banner warn" style="margin-bottom:1rem">ℹ️ ${esc(p.source_note)}</div>` : "";
  $("#planner-out").innerHTML = `
    ${estNote}<div class="banner" style="margin-bottom:1rem">💡 ${esc(p.explanation)}</div>
    <div class="grid g4">
      <div class="stat good"><div class="k">${t("best_sow")}</div><div class="v">${t("week")} ${b.sow_week}</div><div class="s">${fmtDate(b.sow_date)}</div></div>
      <div class="stat"><div class="k">${t("harvest_window")}</div><div class="v">${fmtDate(b.harvest_date).replace(/ \d{4}$/, "")}</div><div class="s">${p.duration_days} ${t("days")}</div></div>
      <div class="stat"><div class="k">${t("exp_price")}</div><div class="v">${inr(b.avg)}/q</div><div class="s">${inr(b.min)} – ${inr(b.max)}</div></div>
      <div class="stat"><div class="k">${t("est_income")}</div><div class="v">${inr(b.est_income)}</div><div class="s">${p.acres} ${t("acres_unit")} · ${p.yield_q_per_acre} q/ಎಕರೆ</div></div>
    </div>
    <h3 style="margin-top:1.4rem">${t("price_chart")}</h3>
    <div class="chart" id="chart"></div>
    <div class="legend"><span><i style="background:#2e9e4f"></i>${t("best")}</span><span><i style="background:#d6452f"></i>${t("weakest")}</span><span><i style="background:#f2b705"></i>${t("selected")}</span><span>${t("chart_note")}</span></div>
    <div class="card" style="margin:1.2rem 0 0;background:var(--surface-2)">
      <div class="grid g2"><div class="field"><label>${t("pick_week")}</label>
        <select id="week-pick">${p.weeks.map(w => `<option value="${w.sow_week}" ${w.sow_week === SEL ? "selected" : ""}>${t("week")} ${w.sow_week} · ${fmtDate(w.sow_date).replace(/ \d{4}$/, "")} → ${fmtDate(w.harvest_date).replace(/ \d{4}$/, "")}</option>`).join("")}</select></div>
        <div class="row" style="align-self:end"><button class="btn gold" id="save-plan">💾 ${t("save_plan")}</button></div></div>
      <div id="sel-out"></div>
    </div>
    <details class="why"><summary>🔍 ${t("why")}</summary><ul>
      <li>${esc(p.why.method)}</li><li>${t("data_label")}: ${esc(p.why.data)}; ${t("years_used")}: ${p.years_used.join(", ")}; ${t("latest_record")}: ${fmtDate(p.why.latest)}</li>
      <li>${t("source")}: ${esc(p.why.source)}</li><li>${t("not_forecast")}</li></ul></details>`;
  priceChart($("#chart"), p.weeks, { selected: SEL, best: b.sow_week, worst: p.worst.sow_week, onPick: w => { SEL = w; renderPlanner(); } });
  $("#week-pick").onchange = e => { SEL = +e.target.value; renderPlanner(); };
  $("#save-plan").onclick = e => withBusy(e.currentTarget, async () => {
    const c = ctx();
    await api("/api/user/plans", { method: "POST", body: { crop: c.crop, district: c.district, sow_date: sel.sow_date, acres: c.acres } });
    toast(LANG === "kn" ? "✔ ಯೋಜನೆ ಉಳಿಸಲಾಗಿದೆ" : "✔ Plan saved"); loadPlans(); runGlut();
  });
  const diff = sel.avg - b.avg;
  $("#sel-out").innerHTML = `<div class="grid g4" style="margin-top:.9rem">
    <div class="stat"><div class="k">${t("harvest_window")}</div><div class="v">${fmtDate(sel.harvest_date).replace(/ \d{4}$/, "")}</div></div>
    <div class="stat ${sel.vs_average_pct >= 0 ? "good" : "bad"}"><div class="k">${t("exp_price")}</div><div class="v">${inr(sel.avg)}/q</div><div class="s">${sel.vs_average_pct >= 0 ? "+" : ""}${sel.vs_average_pct}% ${t("vs_avg")}</div></div>
    <div class="stat"><div class="k">${t("est_income")}</div><div class="v">${inr(sel.est_income)}</div><div class="s">${diff < 0 ? inr(-diff * p.yield_q_per_acre * p.acres) + " " + t("less_than_best") : "= " + t("best")}</div></div>
    <div class="stat"><div class="k">${t("conf")}</div><div class="v">${tag(sel.confidence, "conf-" + sel.confidence)}</div><div class="s">±${inr(sel.std)} spread</div></div></div>
    <p class="small muted" style="margin-top:.6rem">${t("not_forecast")}</p>`;
  runGlut();
}

/* ---------- 2. glut-risk meter ---------- */
async function runGlut() {
  if (!PLAN) return;
  const c = ctx(), sel = PLAN.weeks[SEL - 1], month = sel.sow_date.slice(0, 7);
  $("#glut-card").classList.remove("hidden");
  try {
    const g = await api(`/api/user/glut?crop=${encodeURIComponent(c.crop)}&district=${encodeURIComponent(c.district)}&harvest_week=${sel.harvest_week}&taluk=${encodeURIComponent(c.taluk)}&month=${month}&lang=${LANG}`);
    const s = g.intentions;
    $("#glut-out").innerHTML = `
      <div class="row spread"><div><div class="muted small">${t("glut_for")} (W${sel.harvest_week})</div><div style="font-size:1.6rem;font-weight:800">${tag(g.level, g.level)}</div></div>
        <div class="stat" style="min-width:150px"><div class="k">${t("arrivals_vs_avg")}</div><div class="v">${g.arrivals_ratio}×</div></div></div>
      <div class="meter ${g.level}"><span></span><span></span><span></span></div>
      <div class="banner ${g.level === "High" ? "alert" : g.level === "Medium" ? "warn" : ""}">💡 ${esc(g.explanation)}</div>
      ${s ? `<h3 style="margin-top:1rem">🌾 ${t("sowing_intentions")} ${esc(s.scope)} · ${esc(s.month)}</h3>
        <div class="bar"><i style="width:${s.percent}%"></i></div>
        <p class="small muted">${s.percent}% of ${s.farmers} ${t("farmers_app")} ${esc(cropLabel(c.crop))}. ${s.simulated_fraction > 0 ? `<b>${t("demo_note")}:</b> ${Math.round(s.simulated_fraction * 100)}% ${t("simulated_entries")}` : ""}</p>` : ""}
      <button class="btn ghost sm" id="intent">🌱 ${t("plan_to_sow")}</button>
      <details class="why"><summary>🔍 ${t("why")}</summary><ul><li>${esc(g.why.data)}</li><li>Years used: ${g.years_used.join(", ")}</li><li>${esc(g.note)}</li></ul></details>`;
    $("#intent").onclick = e => withBusy(e.currentTarget, async () => { await api("/api/user/intention", { method: "POST", body: { crop: c.crop, district: c.district, taluk: c.taluk, month } }); toast(LANG === "kn" ? "✔ ಅನಾಮಧೇಯವಾಗಿ ದಾಖಲಿಸಲಾಗಿದೆ" : "✔ Logged anonymously"); runGlut(); });
  } catch (e) { $("#glut-out").innerHTML = `<div class="banner warn">${esc(e.message)}</div>`; }
}

/* ---------- 3. sell or wait ---------- */
function fillMandis() {
  const { district, crop } = ctx();
  const m = META.series.filter(s => s.district === district && s.crop === crop).map(s => s.mandi);
  $("#s-ma").innerHTML = m.map(x => `<option>${esc(x)}</option>`).join("");
  $("#s-mb").innerHTML = `<option value="">${t("none")}</option>` + m.map(x => `<option>${esc(x)}</option>`).join("");
  if (m.length > 1) $("#s-mb").value = m[1];
}
$("#run-sell").onclick = e => withBusy(e.currentTarget, runSell);
async function runSell() {
  const c = ctx();
  const r = LASTSELL = await api("/api/user/sell", { method: "POST", body: {
    crop: c.crop, district: c.district, quantity_q: +$("#s-qty").value, mandi_a: $("#s-ma").value, mandi_b: $("#s-mb").value || null,
    price_a: $("#s-pa").value, price_b: $("#s-pb").value, transport_per_q: +$("#s-tr").value, wait_days: +$("#s-wd").value, lang: LANG } });
  $("#sell-out").innerHTML = `
    <div class="banner" style="margin-bottom:1rem">💡 ${esc(r.explanation)}</div>
    <div class="grid g3">${r.options.map(o => `<div class="opt ${o.key === r.best ? "best" : ""}">${o.key === r.best ? `<span class="ribbon">${t("best_option")}</span>` : ""}
      <div class="muted small">${esc(o.label)}</div><div class="big">${inr(o.net_total)}</div>
      <div class="small">${inr(o.price_per_q)}/q ${o.net_per_q !== undefined ? `· net ${inr(o.net_per_q)}/q` : ""}</div>
      <p class="small muted" style="margin-top:.5rem">${esc(o.detail)}</p></div>`).join("")}</div>
    <p style="margin-top:.8rem">${t("conf")}: ${tag(r.confidence, "conf-" + r.confidence)} · Latest record: ${fmtDate(r.price_date)}</p>
    <details class="why"><summary>🔍 ${t("why")}</summary><ul><li>${esc(r.why.data)}</li><li>Years used: ${r.years_used.join(", ")}</li><li>${esc(r.disclaimer)}</li></ul></details>`;
}

/* ---------- 4. tasks + weather ---------- */
async function loadWeather() {
  const d = META.districts.find(x => x.name === $("#c-district").value);
  const place = d ? d.name : (ctx().district || "your selected location");
  $("#w-place").textContent = "· " + place;
  const out = $("#weather-out"), current = $("#weather-current");
  out.innerHTML = `<div class="muted">${t("loading_weather")}</div>`;
  current.textContent = t("fetching_weather");
  if (!d || !Number.isFinite(Number(d.lat)) || !Number.isFinite(Number(d.lng))) {
    current.textContent = t("weather_custom");
    out.innerHTML = ""; return;
  }
  try {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${d.lat}&longitude=${d.lng}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code&timezone=auto&forecast_days=7`;
    const response = await fetch(url);
    if (!response.ok) throw new Error("Weather provider returned " + response.status);
    const data = await response.json(), c = data.current, w = data.daily;
    const weatherText = code => code === 0 ? t("clear") : code <= 3 ? t("partly_cloudy") : code <= 48 ? t("fog") : code <= 67 ? t("rain") : code <= 77 ? t("snow") : code <= 82 ? t("showers") : code <= 99 ? t("thunderstorm") : t("weather");
    current.innerHTML = `<b>${t("live_now")} · ${esc(place)}</b><br>🌡️ ${Math.round(c.temperature_2m)}°C · ${t("feels_like")} ${Math.round(c.apparent_temperature)}°C · ${weatherText(c.weather_code)}<br>💧 ${t("humidity")} ${Math.round(c.relative_humidity_2m)}% · ${t("wind")} ${Math.round(c.wind_speed_10m)} km/h · ${t("rain")} ${c.precipitation} mm`;
    let wet = [];
    out.innerHTML = w.time.map((day, i) => {
      const probability = w.precipitation_probability_max[i] ?? 0, isWet = probability >= 60;
      if (isWet) wet.push(day);
      const label = i === 0 ? t("today") : i === 1 ? t("tomorrow") : new Date(day+"T00:00:00").toLocaleDateString(LANG === "kn" ? "kn-IN" : "en-IN", { weekday: "short", day: "numeric" });
      const code = w.weather_code[i];
      const icon = code === 0 ? "☀️" : code <= 3 ? "⛅" : code <= 48 ? "🌫️" : code <= 67 || code >= 80 ? "🌧️" : code >= 95 ? "⛈️" : "☁️";
      return `<div class="day ${isWet ? "wet" : ""}"><b>${label}</b><div style="font-size:1.6rem">${icon}</div>${Math.round(w.temperature_2m_max[i])}° / ${Math.round(w.temperature_2m_min[i])}°<div class="small muted">${probability}% · ${w.precipitation_sum[i]}mm</div></div>`;
    }).join("");
    const alert = $("#weather-alert"); alert.classList.toggle("hidden", !wet.length);
    alert.textContent = wet.length ? t("rain_chance") + " " + wet.map(x => fmtDate(x).replace(/ \d{4}$/, "")).join(", ") : "";
  } catch (e) {
    current.textContent = t("weather_failed");
    out.innerHTML = `<div class="muted">${esc(e.message)}</div>`;
  }
}
$("#t-plan").onchange = e => { const o = e.target.selectedOptions[0]; if (o.value) { $("#t-date").value = o.dataset.date; $("#c-crop").value = o.dataset.crop; renderCtxWarn(); runTasks(); } };
$("#run-tasks").onclick = e => withBusy(e.currentTarget, runTasks);
async function runTasks() {
  const c = ctx(); LASTTASK = true;
  const r = await api(`/api/user/tasks?crop=${encodeURIComponent(c.crop)}&sow_date=${$("#t-date").value}`);
  $("#tasks-out").innerHTML = taskHtml(r);
}
function taskHtml(r) {
  return `<p class="muted small">${cropLabel(r.crop)} · ${t("sow_date")}: ${fmtDate(r.sow_date)} · ${t("harvest")} ≈ ${fmtDate(r.harvest_date)} · ${t("tasks_day")} ${r.days_since_sowing}</p>
  <ul class="timeline">${r.tasks.map(x => `<li class="${x.status}"><div class="when">${fmtDate(x.due)} · ${t("tasks_day")} ${x.day_from} ${x.status === "now" ? "· ⏰ " + t("now") : x.status === "done" ? "· ✔ " + t("done") : ""}</div>${esc(LANG === "kn" && x.title_kn ? x.title_kn : x.title)}</li>`).join("")}</ul>
  <p class="small muted">${esc(r.source_note)}</p>`;
}

/* ---------- 5. ask / trust layer ---------- */

/* ---------- 5. Bilingual AI assistant: English + Kannada ---------- */

function chatSay(who, text) {
  const message = document.createElement("div");
  message.className = "msg " + who;
  message.textContent = text;
  $("#chat").appendChild(message);
  $("#chat").scrollTop = $("#chat").scrollHeight;
}

// Prefer the script actually used by the farmer. The dashboard language is
// used only when the message does not clearly identify a language.
function detectQuestionLanguage(question) {
  const hasKannada = /[\u0C80-\u0CFF]/.test(question);
  const hasLatin = /[A-Za-z]/.test(question);
  if (hasKannada && !hasLatin) return "kn";
  if (hasLatin && !hasKannada) return "en";
  return LANG;
}

async function sendAsk(question) {
  question = (question || $("#ask-in").value).trim();

  if (!question) return;

  const button = $("#ask-send");

  if (button.disabled) return;

  $("#ask-in").value = "";
  chatSay("me", question);

  const questionLang = detectQuestionLanguage(question);

  const c = ctx();

  const context = `
Farmer's selected information:
District: ${c.district}
Taluk: ${c.taluk}
Crop: ${c.crop}
Land: ${c.acres} acres.

Answer the farmer's actual question.
Use this information only when relevant.
Do not invent missing data.
  `;

  button.disabled = true;

  const oldButtonText = button.textContent;
  button.textContent = questionLang === "kn" ? "ಕಳುಹಿಸಲಾಗುತ್ತಿದೆ..." : "Sending...";

  try {
    const result = await api("/api/user/ask", {
      method: "POST",
      body: {
        question: question,
        lang: questionLang,
        context: context
      }
    });

    chatSay("bot", result.answer);

  } catch (error) {
    chatSay(
      "bot",
      questionLang === "kn"
        ? "ಕ್ಷಮಿಸಿ. ಸಂಪರ್ಕದಲ್ಲಿ ಸಮಸ್ಯೆ ಉಂಟಾಗಿದೆ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
        : "Sorry, there was a connection problem. Please try again."
    );

    console.error("Chatbot error:", error);

  } finally {
    button.disabled = false;
    button.textContent = oldButtonText;
  }
}

// Send button
$("#ask-send").onclick = () => sendAsk();

// Enter key
$("#ask-in").onkeydown = event => {
  if (event.key === "Enter") {
    event.preventDefault();
    sendAsk();
  }
};

// Suggested questions
$$(".chips .chip").forEach(chip => {
  chip.onclick = () => sendAsk(chip.textContent);
});

// Record audio locally and send WAV audio to the backend for Kannada/English
// transcription. This avoids depending on Edge/Chrome's separate speech network.
let voiceRecorder = null;
let voiceChunks = [];
let voiceStream = null;

function audioBufferToWav(buffer) {
  const channels = buffer.numberOfChannels;
  const sampleRate = buffer.sampleRate;
  const frames = buffer.length;
  const bytes = new ArrayBuffer(44 + frames * channels * 2);
  const view = new DataView(bytes);
  const write = (offset, value) => {
    for (let i = 0; i < value.length; i++) view.setUint8(offset + i, value.charCodeAt(i));
  };
  write(0, "RIFF"); view.setUint32(4, 36 + frames * channels * 2, true);
  write(8, "WAVE"); write(12, "fmt "); view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); view.setUint16(22, channels, true);
  view.setUint32(24, sampleRate, true); view.setUint32(28, sampleRate * channels * 2, true);
  view.setUint16(32, channels * 2, true); view.setUint16(34, 16, true);
  write(36, "data"); view.setUint32(40, frames * channels * 2, true);
  let offset = 44;
  for (let i = 0; i < frames; i++) {
    for (let channel = 0; channel < channels; channel++) {
      const sample = Math.max(-1, Math.min(1, buffer.getChannelData(channel)[i]));
      view.setInt16(offset, sample < 0 ? sample * 32768 : sample * 32767, true);
      offset += 2;
    }
  }
  return new Blob([bytes], { type: "audio/wav" });
}

async function finishVoiceRecording() {
  const recorder = voiceRecorder;
  if (!recorder) return;
  recorder.onstop = async () => {
    try {
      if (voiceStream) voiceStream.getTracks().forEach(track => track.stop());
      voiceStream = null;
      const audioBlob = new Blob(voiceChunks, { type: recorder.mimeType || "audio/webm" });
      voiceChunks = [];
      if (!audioBlob.size) throw new Error("No audio was recorded. Please try again.");
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const decoded = await audioContext.decodeAudioData(await audioBlob.arrayBuffer());
      const wavBlob = audioBufferToWav(decoded);
      await audioContext.close();
      const reader = new FileReader();
      reader.onloadend = async () => {
        try {
          const base64 = String(reader.result).split(",")[1];
          toast(LANG === "kn" ? "ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಪರಿವರ್ತಿಸಲಾಗುತ್ತಿದೆ..." : "Transcribing your voice...");
          const result = await api("/api/user/transcribe", {
            method: "POST", body: { audio: base64, mime_type: "audio/wav", lang: LANG }
          });
          $("#ask-in").value = result.transcript;
          sendAsk(result.transcript);
        } catch (error) { toast(error.message, true); }
      };
      reader.readAsDataURL(wavBlob);
    } catch (error) {
      if (voiceStream) voiceStream.getTracks().forEach(track => track.stop());
      voiceStream = null;
      toast(/decode/i.test(error.message || "") ? "This browser could not process the recording. Please open the app in Chrome." : (error.message || "Could not process the recording. Please try again."), true);
    } finally {
      voiceRecorder = null;
      $("#mic").textContent = "🎤";
    }
  };
  recorder.stop();
}

// Voice input: Chrome's own speech recognition (asks for microphone permission, supports en-IN / kn-IN).
// Only if the browser has no speech recognition do we fall back to recording + server transcription.
const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;

function startSpeechRecognition() {
  recognition = new SpeechRec();
  recognition.lang = LANG === "kn" ? "kn-IN" : "en-IN";
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  let gotResult = false;
  recognition.onstart = () => {
    $("#mic").textContent = "🎙️";
    toast(LANG === "kn" ? "ಕೇಳುತ್ತಿದ್ದೇನೆ... ಈಗ ಮಾತನಾಡಿ." : "Listening... Speak now.");
  };
  recognition.onresult = event => {
    gotResult = true;
    const transcript = event.results[0][0].transcript;
    $("#ask-in").value = transcript;
    sendAsk(transcript);
  };
  recognition.onerror = event => {
    const errors = {
      "not-allowed": "Please allow microphone permission (click the lock icon in the address bar).",
      "service-not-allowed": "Speech recognition is not allowed in this browser. Open the app in Chrome.",
      "no-speech": "No speech detected. Please try again.",
      "audio-capture": "No microphone detected.",
      "network": "Speech recognition needs an internet connection.",
      "language-not-supported": "This language is not supported for voice here."
    };
    if (event.error !== "aborted") toast(errors[event.error] || "Voice recognition failed.", true);
  };
  recognition.onend = () => { $("#mic").textContent = "🎤"; recognition = null; };
  try { recognition.start(); }
  catch (error) { recognition = null; $("#mic").textContent = "🎤"; toast("Could not start microphone. Try again.", true); }
}

$("#mic").onclick = async () => {
  if (SpeechRec) {
    if (recognition) { recognition.stop(); return; }   // tap again to finish
    return startSpeechRecognition();
  }
  // ---- fallback: browser without speech recognition (e.g. an embedded preview) ----
  if (voiceRecorder && voiceRecorder.state === "recording") {
    $("#mic").textContent = "⌛";
    await finishVoiceRecording();
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    toast("Voice input is not supported in this browser. Please open the app in Chrome.", true);
    return;
  }
  try {
    voiceStream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    voiceChunks = [];
    voiceRecorder = new MediaRecorder(voiceStream);
    voiceRecorder.ondataavailable = event => { if (event.data && event.data.size) voiceChunks.push(event.data); };
    voiceRecorder.start();
    $("#mic").textContent = "⏹";
    toast(LANG === "kn" ? "ಕೇಳುತ್ತಿದ್ದೇನೆ... ಮುಗಿದ ನಂತರ ಮೈಕ್ ಬಟನ್ ಒತ್ತಿ." : "Listening... Press the microphone button again when finished.");
  } catch (error) {
    if (voiceStream) voiceStream.getTracks().forEach(track => track.stop());
    voiceStream = null; voiceRecorder = null;
    toast(error.name === "NotAllowedError" ? "Microphone permission is blocked. Allow it for localhost in the browser site settings." : "Could not access the microphone.", true);
  }
};

// let CHAT_HISTORY = [];
// let recognition = null;

// function chatSay(who, text) {
//     const message = document.createElement("div");
//     message.className = "msg " + who;
//     message.textContent = text;

//     $("#chat").appendChild(message);
//     $("#chat").scrollTop = $("#chat").scrollHeight;
// }

// async function sendAsk(q) {
//     q = (q || $("#ask-in").value).trim();

//     if (!q) return;

//     const sendButton = $("#ask-send");

//     if (sendButton.disabled) return;

//     $("#ask-in").value = "";
//     chatSay("me", q);

//     // Save the previous conversation before adding this question.
//     const previousHistory = CHAT_HISTORY.slice(-10);

//     CHAT_HISTORY.push({
//         role: "user",
//         text: q
//     });

//     const farmer = ctx();

//     const context = `
// Farmer name: ${ME.name}
// District: ${farmer.district}
// Taluk: ${farmer.taluk}
// Selected crop: ${farmer.crop}
// Land: ${farmer.acres} acres

// Important:
// Only use the information above when relevant.
// Do not invent missing farmer information.
//     `;

//     sendButton.disabled = true;
//     sendButton.textContent = "Thinking...";

//     try {
//         const response = await api("/api/user/ask", {
//             method: "POST",
//             body: {
//                 question: q,
//                 lang: LANG,
//                 context: context,
//                 history: previousHistory
//             }
//         });

//         chatSay("bot", response.answer);

//         // Save Gemini's answer for the next question.
//         if (response.source === "gemini") {
//             CHAT_HISTORY.push({
//                 role: "model",
//                 text: response.answer
//             });
//         }

//         // Keep the conversation limited to recent messages.
//         CHAT_HISTORY = CHAT_HISTORY.slice(-10);

//     } catch (error) {
//         chatSay("bot", "Sorry, something went wrong: " + error.message);

//         // Remove unanswered user message from conversation history.
//         CHAT_HISTORY.pop();

//     } finally {
//         sendButton.disabled = false;
//         sendButton.textContent = LANG === "kn" ? "ಕಳುಹಿಸಿ" : "Send";
//     }
// }

// $("#ask-send").onclick = () => sendAsk();

// $("#ask-in").onkeydown = event => {
//     if (event.key === "Enter") {
//         event.preventDefault();
//         sendAsk();
//     }
// };

// // Suggested questions
// $$(".chips .chip").forEach(button => {
//     button.onclick = () => sendAsk(button.textContent);
// });

// // Voice input
// $("#mic").onclick = () => {

//     const SpeechRecognition =
//         window.SpeechRecognition ||
//         window.webkitSpeechRecognition;

//     if (!SpeechRecognition) {
//         toast(
//             "Voice recognition is not supported. Please use updated Chrome.",
//             true
//         );
//         return;
//     }

//     if (recognition) {
//         recognition.abort();
//         recognition = null;
//     }

//     recognition = new SpeechRecognition();

//     recognition.lang = LANG === "kn" ? "kn-IN" : "en-IN";
//     recognition.continuous = false;
//     recognition.interimResults = false;
//     recognition.maxAlternatives = 1;

//     recognition.onstart = () => {
//         $("#mic").textContent = "🎙️";
//         toast("Listening... Speak now.");
//     };

//     recognition.onresult = event => {
//         const transcript = event.results[0][0].transcript;

//         $("#ask-in").value = transcript;

//         recognition = null;

//         sendAsk(transcript);
//     };

//     recognition.onerror = event => {
//         recognition = null;
//         $("#mic").textContent = "🎤";

//         const errors = {
//             "not-allowed": "Please allow microphone permission in Chrome.",
//             "no-speech": "No speech detected. Please try again.",
//             "audio-capture": "No microphone detected.",
//             "network": "Speech recognition network error.",
//             "service-not-allowed": "Speech recognition service is unavailable.",
//             "aborted": "Voice input cancelled."
//         };

//         if (event.error !== "aborted") {
//             toast(errors[event.error] || "Voice recognition failed.", true);
//         }
//     };

//     recognition.onend = () => {
//         $("#mic").textContent = "🎤";
//         recognition = null;
//     };

//     try {
//         recognition.start();
//     } catch (error) {
//         recognition = null;
//         $("#mic").textContent = "🎤";
//         toast("Could not start microphone. Try again.", true);
//     }
// };


/* ---------- my plans ---------- */
async function loadPlans() {
  const { plans } = await api("/api/user/plans").catch(() => ({ plans: [] }));
  $("#t-plan").innerHTML = '<option value="">—</option>' + plans.map(p => `<option value="${p.id}" data-date="${p.sow_date}" data-crop="${esc(p.crop)}">${esc(cropLabel(p.crop))} · ${fmtDate(p.sow_date)}</option>`).join("");
  $("#plans-out").innerHTML = plans.length ? plans.map(p => `<div class="card"><div class="row spread"><h2>🌱 ${esc(cropLabel(p.crop))} <span class="muted small">${esc(p.district)} · ${p.acres} acres</span></h2>
      <button class="btn danger sm" data-del="${p.id}">${t("delete")}</button></div>${p.tasks ? taskHtml(p.tasks) : ""}</div>`).join("")
    : `<div class="card empty">${t("no_plans")}</div>`;
  $$("[data-del]").forEach(b => b.onclick = async () => { await api("/api/user/plans/" + b.dataset.del, { method: "DELETE" }); loadPlans(); });
}
