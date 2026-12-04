const table = (cols, data, empty = "Nothing here yet.") => data.length
  ? `<table><thead><tr>${cols.map(c => `<th>${c[0]}</th>`).join("")}</tr></thead><tbody>${data.map(r => `<tr>${cols.map(c => `<td>${c[1](r)}</td>`).join("")}</tr>`).join("")}</tbody></table>`
  : `<div class="empty">${empty}</div>`;
const ask = m => confirm(m);

(async function init() {
  if (!localStorage.getItem(TOKEN_KEY)) return location.href = "./";
  try { $("#me").textContent = (await api("/api/admin/me")).admin.name; } catch (e) { return toast(e.message, true); }
  loadOverview();
})();
$("#logout").onclick = () => { localStorage.removeItem(TOKEN_KEY); location.href = "./"; };
const loaders = { market: loadMarket, shop: loadShopRequests, overview: loadOverview, farmers: loadFarmers, crops: loadCrops, prices: loadPrices, intentions: loadIntentions, admins: loadAdmins };
$("#nav").onclick = e => {
  const b = e.target.closest("button"); if (!b) return;
  $$("#nav button").forEach(x => x.classList.toggle("on", x === b));
  $$("main section").forEach(s => s.classList.toggle("hidden", s.id !== "tab-" + b.dataset.tab));
  loaders[b.dataset.tab]().catch(err => toast(err.message, true));
};
const guard = fn => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message, true); } };

async function loadOverview() {
  const s = await api("/api/admin/stats"), max = Math.max(1, ...s.top_crops.map(c => c.n));
  $("#ov").innerHTML = `<div class="grid g4">
    <div class="stat"><div class="k">Farmers</div><div class="v">${s.farmers}</div></div>
    <div class="stat"><div class="k">Saved plans</div><div class="v">${s.plans}</div></div>
    <div class="stat"><div class="k">Price records</div><div class="v">${s.price_records.toLocaleString("en-IN")}</div></div>
    <div class="stat"><div class="k">Crops</div><div class="v">${s.crops}</div></div>
    <div class="stat good"><div class="k">Real intentions</div><div class="v">${s.real_intentions}</div></div>
    <div class="stat"><div class="k">Simulated intentions</div><div class="v">${s.simulated_intentions}</div><div class="s">demo seed</div></div></div>
    <div class="grid g2" style="margin-top:1rem">
    <div class="card"><h2>Most planned crops</h2>${s.top_crops.length ? s.top_crops.map(c => `<div style="margin:.6rem 0"><div class="row spread small"><b>${esc(c.crop)}</b><span>${c.n}</span></div><div class="bar"><i style="width:${100 * c.n / max}%"></i></div></div>`).join("") : '<div class="empty">No plans saved yet.</div>'}</div>
    <div class="card"><h2>Recent sign-ups</h2>${table([["Day", r => esc(r.day)], ["New farmers", r => r.n]], s.signups)}</div></div>`;
}

async function loadFarmers() {
  const { users } = await api("/api/admin/users");
  $("#farmers").innerHTML = table([["Name", r => esc(r.name)], ["Email", r => esc(r.email)], ["Phone", r => esc(r.phone || "—")], ["District", r => esc(r.district || "—")], ["Taluk", r => esc(r.taluk || "—")], ["Plans", r => r.plans], ["Joined", r => esc((r.created_at || "").slice(0, 10))],
    ["", r => `<button class="btn danger sm" data-del="${r.id}">Delete</button>`]], users);
  $$("[data-del]", $("#farmers")).forEach(b => b.onclick = guard(async () => { if (!ask("Delete this farmer and their plans?")) return; await api("/api/admin/users/" + b.dataset.del, { method: "DELETE" }); toast("Deleted"); loadFarmers(); }));
}

async function loadCrops() {
  const { crops } = await api("/api/admin/crops");
  $("#crops").innerHTML = table([["Crop", r => `<b>${esc(r.name)}</b> ${esc(r.name_kn || "")}`], ["Days", r => r.duration_days], ["Yield q/acre", r => r.yield_q_per_acre], ["Spoilage %/day", r => r.spoilage_pct_per_day], ["", r => `<button class="btn ghost sm" data-edit="${esc(r.name)}">Edit</button>`]], crops);
  $$("[data-edit]", $("#crops")).forEach(b => b.onclick = () => { const c = crops.find(x => x.name === b.dataset.edit);
    $("#cr-name").value = c.name; $("#cr-kn").value = c.name_kn || ""; $("#cr-days").value = c.duration_days; $("#cr-yield").value = c.yield_q_per_acre; $("#cr-spoil").value = c.spoilage_pct_per_day; window.scrollTo({ top: 0, behavior: "smooth" }); });
  const cur = $("#tk-crop").value;
  $("#tk-crop").innerHTML = crops.map(c => `<option>${esc(c.name)}</option>`).join(""); if (cur) $("#tk-crop").value = cur;
  loadTasks();
}
$("#cr-save").onclick = e => withBusy(e.currentTarget, async () => {
  await api("/api/admin/crops", { method: "POST", body: { name: $("#cr-name").value.trim(), name_kn: $("#cr-kn").value, duration_days: $("#cr-days").value, yield_q_per_acre: $("#cr-yield").value, spoilage_pct_per_day: $("#cr-spoil").value } });
  toast("Crop saved"); loadCrops(); });
$("#tk-crop").onchange = guard(loadTasks);
async function loadTasks() {
  if (!$("#tk-crop").value) return;
  const { tasks } = await api("/api/admin/tasks/" + encodeURIComponent($("#tk-crop").value));
  $("#tasks").innerHTML = table([["Day", r => r.day_from], ["Task", r => esc(r.title)], ["Kannada", r => esc(r.title_kn || "—")], ["", r => `<button class="btn danger sm" data-t="${r.id}">×</button>`]], tasks, "No tasks for this crop.");
  $$("[data-t]", $("#tasks")).forEach(b => b.onclick = guard(async () => { await api("/api/admin/tasks/" + b.dataset.t, { method: "DELETE" }); loadTasks(); }));
}
$("#tk-add").onclick = e => withBusy(e.currentTarget, async () => {
  await api("/api/admin/tasks", { method: "POST", body: { crop: $("#tk-crop").value, day_from: $("#tk-day").value, title: $("#tk-en").value, title_kn: $("#tk-kn").value } });
  $("#tk-en").value = $("#tk-kn").value = ""; loadTasks(); });

async function loadPrices() {
  const { series } = await api("/api/admin/prices");
  $("#series").innerHTML = table([["Crop", r => esc(r.crop)], ["District", r => esc(r.district)], ["Mandi", r => esc(r.mandi)], ["Records", r => r.records], ["From", r => r.first_date], ["To", r => r.last_date], ["Avg ₹/q", r => r.avg_price],
    ["", r => `<button class="btn danger sm" data-s='${esc(JSON.stringify([r.crop, r.district, r.mandi]))}'>Delete</button>`]], series);
  $$("[data-s]", $("#series")).forEach(b => b.onclick = guard(async () => { const [crop, district, mandi] = JSON.parse(b.dataset.s); if (!ask(`Delete all ${crop} / ${mandi} records?`)) return;
    await api("/api/admin/prices", { method: "DELETE", body: { crop, district, mandi } }); loadPrices(); }));
}
$("#csv-up").onclick = e => withBusy(e.currentTarget, async () => {
  const f = $("#csv-file").files[0]; if (!f) throw new Error("Choose a CSV file first");
  const r = await api("/api/admin/prices/upload", { method: "POST", body: { csv: await f.text() } });
  $("#csv-msg").textContent = `Inserted ${r.inserted} rows. Skipped ${r.skipped}${r.skipped ? " (rows: " + r.skipped_rows.join(", ") + ")" : ""}.`;
  toast("Upload finished"); loadPrices(); });
$("#csv-sample").onclick = () => {
  const csv = "crop,district,mandi,date,modal_price,arrivals\nTomato,Kolar,Kolar APMC,2025-01-06,1450,320\nTomato,Kolar,Kolar APMC,2025-01-13,1520,300\nRagi,Hassan,Hassan APMC,2025-01-06,3650,210\n";
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = "sample_prices.csv"; a.click();
};

async function loadIntentions() {
  const { intentions } = await api("/api/admin/intentions");
  $("#intent").innerHTML = table([["Month", r => r.month], ["District", r => esc(r.district)], ["Crop", r => esc(r.crop)], ["Farmers", r => r.n], ["Simulated", r => r.simulated]], intentions);
}

async function loadAdmins() {
  const { admins } = await api("/api/admin/admins");
  $("#admins").innerHTML = table([["Name", r => esc(r.name)], ["Email", r => esc(r.email)], ["Created", r => esc((r.created_at || "").slice(0, 10))]], admins);
}
$("#ad-add").onclick = e => withBusy(e.currentTarget, async () => {
  await api("/api/admin/admins", { method: "POST", body: { name: $("#ad-name").value, email: $("#ad-email").value, password: $("#ad-pass").value } });
  toast("Admin created"); $("#ad-name").value = $("#ad-email").value = $("#ad-pass").value = ""; loadAdmins(); });


async function loadMarket(){
 const [r,n]=await Promise.all([api('/api/admin/market-listings'),api('/api/admin/market-notifications')]);
 $('#market-count').textContent=n.unread;
 $('#market-notices').innerHTML=n.notifications.length?n.notifications.slice(0,12).map(x=>`<div class="banner ${x.read?'':'warn'}">🔔 ${esc(x.message)} <span class="small muted">${esc((x.created_at||'').slice(0,16).replace('T',' '))}</span></div>`).join(''):'<p class="muted">No notifications.</p>';
 $('#market-offers').innerHTML=r.listings.length?r.listings.map(x=>`<div class="card"><div class="row spread"><h3>${esc(x.crop)} · ${esc(x.quantity_q)} quintals</h3><span class="badge">${esc(x.status)}${x.demo?' · sample':''}</span></div><p><b>${esc(x.farmer_name)}</b> · ${esc(x.district)} / ${esc(x.taluk)} · ${esc(x.quality)}</p><p>Farmer asking: <b>${inr(x.asking_price)}/q</b> · Harvest ready: ${esc(x.harvest_date)}</p><p>${esc(x.notes||'')}</p>${x.counter_price?`<p>Counter proposed: <b>${inr(x.counter_price)}/q</b></p>`:''}${['pending','countered'].includes(x.status)?`<div class="grid g3"><div class="field"><label>Counter price (₹/q)</label><input type="number" min="1" id="cp-${x.id}" value="${x.asking_price}"></div><div class="field"><label>Admin note</label><input id="cn-${x.id}" placeholder="Optional note"></div><div class="row" style="align-self:end;flex-wrap:wrap"><button class="btn" data-decision="accept" data-id="${x.id}">Accept</button><button class="btn danger" data-decision="reject" data-id="${x.id}">Reject</button><button class="btn ghost" data-decision="counter" data-id="${x.id}">Counter</button></div></div>`:''}</div>`).join(''):'<div class="empty">No offers yet.</div>';
 $$('[data-decision]').forEach(b=>b.onclick=async()=>{try{const id=b.dataset.id,action=b.dataset.decision;const body={action,note:$('#cn-'+id)?.value||''};if(action==='counter')body.counter_price=$('#cp-'+id).value;await api(`/api/admin/market-listings/${id}/decision`,{method:'POST',body});toast('Decision sent to farmer');loadMarket()}catch(e){toast(e.message,true)}});
 await api('/api/admin/market-notifications/read',{method:'POST',body:{}}).catch(()=>{});
}
$('#market-refresh')?.addEventListener('click',()=>loadMarket().catch(e=>toast(e.message,true)));
// Poll the marketplace badge so new farmer submissions surface on the dashboard.
setInterval(async()=>{try{const n=await api('/api/admin/market-notifications');$('#market-count').textContent=n.unread;}catch(e){}},20000);


async function loadShopRequests() {
  const {requests}=await api("/api/admin/shop-requests");
  const target=$("#admin-shop-requests");
  target.innerHTML=requests.length?requests.map(r=>`<div class="card">
    <div class="row spread"><h3>${esc(r.item_name)} × ${esc(r.quantity)} ${esc(r.unit||"")}</h3><span class="badge">${esc(r.status)}</span></div>
    <p>Farmer: <b>${esc(r.farmer_name)}</b> · ${esc(r.category)} · ${esc((r.created_at||"").slice(0,10))}</p>
    <p class="small muted">${esc(r.message||"No additional note")}</p>
    <p class="small">Seller/admin note: ${esc(r.admin_note||"—")}</p>
    <div class="row"><button class="btn sm" data-shop-status="contacted" data-id="${r.id}">Mark contacted</button><button class="btn ghost sm" data-shop-status="fulfilled" data-id="${r.id}">Mark fulfilled</button><button class="btn danger sm" data-shop-status="unavailable" data-id="${r.id}">Unavailable</button></div>
  </div>`).join(""):'<div class="empty">No store requests yet.</div>';
  $$("[data-shop-status]",target).forEach(button=>button.onclick=guard(async()=>{
    const note=prompt("Optional note for the farmer:")||"";
    await api(`/api/admin/shop-requests/${button.dataset.id}/decision`,{method:"POST",body:{status:button.dataset.shopStatus,note}});
    toast("Store request updated");loadShopRequests();
  }));
}
$("#shop-requests-refresh")?.addEventListener("click",guard(loadShopRequests));
