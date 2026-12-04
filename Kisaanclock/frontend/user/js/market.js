// MongoDB-backed crop advisor and produce offer workflow.
const CROP_KN = {Tomato:"ಟೊಮೆಟೊ",Ragi:"ರಾಗಿ",Maize:"ಮೆಕ್ಕೆಜೋಳ",Cowpea:"ಅಲಸಂದೆ","Green gram":"ಹೆಸರುಕಾಳು","Arecanut (intercrop: banana)":"ಅಡಿಕೆ (ಅಂತರಬೆಳೆ: ಬಾಳೆ)"};
const ADVICE_TEXT_KN = {
 "Tomato":"ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ; ಗಿಡಕ್ಕೆ ಆಧಾರ ನೀಡಿ ಮತ್ತು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
 "Ragi":"ಗಿಡ ಬೆಳೆದ ನಂತರ ಬರವನ್ನು ತಾಳುತ್ತದೆ; ಆರಂಭಿಕ ಹಂತದಲ್ಲಿ ಕಳೆ ತೆಗೆಯುವುದು ಮುಖ್ಯ.",
 "Maize":"ಹೂ ಬಿಡುವ ಮತ್ತು ಕಾಳು ತುಂಬುವ ಸಮಯದಲ್ಲಿ ತೇವಾಂಶ ಅಗತ್ಯ; ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
 "Cowpea":"ಕಡಿಮೆ ಅವಧಿಯ ದ್ವಿದಳ ಬೆಳೆ; ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
 "Green gram":"ಕಡಿಮೆ ಅವಧಿಯ ಬೆಳೆ; ಹೂ ಬಿಡುವ ಮತ್ತು ಕಾಯಿ ಪಕ್ವವಾಗುವಾಗ ಅತಿಯಾದ ಮಳೆಗೆ ಸೂಕ್ಷ್ಮ.",
 "Arecanut (intercrop: banana)":"ದೀರ್ಘಾವಧಿಯ ತೋಟದ ಬೆಳೆ; ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರದ ಸಲಹೆಯೊಂದಿಗೆ ಸೂಕ್ತತೆಯನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."
};
async function loadAdvice(){
 const soil=$("#a-soil").value==="__other__"?$("#a-soil-other").value.trim():$("#a-soil").value;
 const season=$("#a-season").value==="__other__"?$("#a-season-other").value.trim():$("#a-season").value;
 if(!soil||!season){toast(LANG==="kn"?"ದಯವಿಟ್ಟು ಮಣ್ಣಿನ ವಿಧ ಅಥವಾ ಋತುವನ್ನು ನಮೂದಿಸಿ.":"Please enter the custom soil type or season.",true);return;}
 const p=new URLSearchParams({soil,water_mm:$("#a-water").value,season,district:ctx().district});
 const r=await api("/api/user/crop-advice?"+p); const out=$("#advice-out");
 out.innerHTML=r.recommendations.length?r.recommendations.map(c=>`<div class="card"><div class="row spread"><h3>🌾 ${esc(LANG==="kn"?(CROP_KN[c.name]||c.name):c.name)}</h3><b>${c.score}% match</b></div><div class="grid g4"><div class="stat"><div class="k">${t("time_to_harvest")}</div><div class="v">${c.duration_days} ${t("days")}</div></div><div class="stat"><div class="k">${t("water_estimate")} · ${ctx().acres} ${t("acres_unit")}</div><div class="v">${c.water_mm} mm</div><div class="s">≈ ${Math.round(c.water_mm*4046.86*ctx().acres).toLocaleString("en-IN")} litres</div></div><div class="stat"><div class="k">${t("yield_reference")}</div><div class="v">${c.yield_q_acre||t("long_term")} q/${t("acres_unit")}</div></div><div class="stat"><div class="k">${t("estimated_gross")} · ${ctx().acres} ${t("acres_unit")}</div><div class="v">${c.estimated_gross_per_acre?inr(c.estimated_gross_per_acre*ctx().acres):"—"}</div></div></div><p>${esc(LANG==="kn"?(ADVICE_TEXT_KN[c.name]||c.notes):c.notes)} ${esc(LANG==="kn"?"ಸ್ಥಳೀಯವಾಗಿ ಶಿಫಾರಸು ಮಾಡಿದ ಬೀಜ ಪ್ರಮಾಣ ಮತ್ತು ಅಂತರವನ್ನು ಅನುಸರಿಸಿ.":c.seed_rate)}</p><h4>${t("sample_comparison")}</h4>${(c.markets||[]).map(m=>`<span class="badge">${esc(m.market)}: ${inr(m.price)}</span> `).join("")}<p class="small muted">${t("best_sample_market")}: ${c.best_market?esc(c.best_market.market)+" — "+inr(c.best_market.price)+"/q":t("no_sample_quote")}</p></div>`).join(""):`<div class="empty">${t("no_crop_records")}</div>`;
 out.innerHTML+=`<p class="small muted">${esc(r.disclaimer)} ${t("sample_disclaimer")}</p>`;
}
async function loadMarket(){
 const [mine,notes]=await Promise.all([api("/api/user/market-listings"),api("/api/user/market-notifications")]);
 $("#m-notices").innerHTML=notes.notifications.length?notes.notifications.map(n=>`<div class="banner ${n.read?'':'warn'}">🔔 ${esc(n.message)} <span class="small muted">${esc((n.created_at||'').slice(0,16).replace('T',' '))}</span></div>`).join(""):`<p class="muted">${t("no_admin_messages")}</p>`;
 $("#m-listings").innerHTML=mine.listings.length?mine.listings.map(x=>`<div class="card"><div class="row spread"><h3>${esc(LANG==="kn"?(CROP_KN[x.crop]||x.crop):x.crop)} · ${esc(x.quantity_q)} q</h3><span class="badge">${esc(LANG==="kn"?({pending:"ಬಾಕಿ",accepted:"ಸ್ವೀಕರಿಸಲಾಗಿದೆ",rejected:"ತಿರಸ್ಕರಿಸಲಾಗಿದೆ",countered:"ಪ್ರತಿಬೆಲೆ ಸೂಚಿಸಲಾಗಿದೆ",farmer_rejected:"ರೈತರು ತಿರಸ್ಕರಿಸಿದ್ದಾರೆ"}[x.status]||x.status):x.status)}</span></div><p>${t("asking")}: ${inr(x.asking_price)}/q · ${t("quality")}: ${esc(x.quality)} · ${t("ready")}: ${esc(x.harvest_date)}</p>${x.counter_price?`<div class="banner warn">${t("admin_counter")}: <b>${inr(x.counter_price)}/ಕ್ವಿಂಟಾಲ್</b> ${esc(x.admin_note||'')}<div class="row" style="margin-top:.6rem"><button class="btn" data-respond="accept" data-id="${x.id}">${t("accept_counter")}</button><button class="btn danger" data-respond="reject" data-id="${x.id}">${t("reject_counter")}</button></div></div>`:''}${x.admin_note&&!x.counter_price?`<p class="small muted">${t("admin_note")}: ${esc(x.admin_note)}</p>`:''}</div>`).join(""):`<div class="empty">${t("no_offers")}</div>`;
 $$('[data-respond]').forEach(b=>b.onclick=async()=>{try{await api(`/api/user/market-listings/${b.dataset.id}/respond`,{method:'POST',body:{action:b.dataset.respond}});toast(t("response_sent"));loadMarket()}catch(e){toast(e.message,true)}});
}
$("#a-run").onclick=e=>withBusy(e.currentTarget,loadAdvice);
$("#m-submit").onclick=e=>withBusy(e.currentTarget,async()=>{const crop=$("#m-crop").value==="__other__"?$("#m-crop-other").value.trim():$("#m-crop").value;if(!crop)throw new Error(LANG==="kn"?"ದಯವಿಟ್ಟು ಬೆಳೆಯ ಹೆಸರನ್ನು ನಮೂದಿಸಿ.":"Please enter the crop name.");await api('/api/user/market-listings',{method:'POST',body:{crop,quantity_q:$("#m-qty").value,asking_price:$("#m-price").value,quality:$("#m-quality").value,harvest_date:$("#m-date").value,notes:$("#m-notes").value}});toast(t("offer_sent"));loadMarket()});
$("#m-refresh").onclick=()=>loadMarket().catch(e=>toast(e.message,true));
const oldNavMarket= $("#nav").onclick;
$("#nav").addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.tab==='market'){ $("#m-date").value=new Date().toISOString().slice(0,10); $("#m-crop").innerHTML=META.crops.map(x=>`<option>${esc(x.name)}</option>`).join("")+'<option value="__other__">Other…</option>'; loadMarket().catch(err=>toast(err.message,true)); }});


// Custom "Other" fields in the crop advisor and harvested-crop form.
$("#a-soil").addEventListener("change",()=>{const show=$("#a-soil").value==="__other__";$("#a-soil-other").classList.toggle("hidden",!show);if(show)$("#a-soil-other").focus();});
$("#a-season").addEventListener("change",()=>{const show=$("#a-season").value==="__other__";$("#a-season-other").classList.toggle("hidden",!show);if(show)$("#a-season-other").focus();});

//i updatedddd


const SHOP_KN = {
  "seed-ragi": {
    name: "ಪ್ರಮಾಣೀಕೃತ ರಾಗಿ ಬೀಜಗಳು",
    desc: "ಬಿತ್ತನೆಗಾಗಿ ಪ್ರಮಾಣೀಕೃತ ರಾಗಿ ಬೀಜಗಳು. ಸ್ಥಳೀಯವಾಗಿ ಶಿಫಾರಸು ಮಾಡಿದ ತಳಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    unit: "1 ಕೆ.ಜಿ. ಪ್ಯಾಕೆಟ್",
    seller: "ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"
  },
  "seed-tomato": {
    name: "ಟೊಮೆಟೊ ಬೀಜಗಳು",
    desc: "ನರ್ಸರಿಯಲ್ಲಿ ಸಸಿ ಬೆಳೆಸಲು ತರಕಾರಿ ಬೀಜಗಳು. ತಳಿ ಮತ್ತು ಋತುವನ್ನು ಪರಿಶೀಲಿಸಿ.",
    unit: "10 ಗ್ರಾಂ ಪ್ಯಾಕೆಟ್",
    seller: "ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"
  },
  "seed-cowpea": {
    name: "ಅಲಸಂದೆ ಬೀಜಗಳು",
    desc: "ಕಡಿಮೆ ಅವಧಿಯ ದ್ವಿದಳ ಧಾನ್ಯ ಬೆಳೆಗೆ ಅಲಸಂದೆ ಬೀಜಗಳು.",
    unit: "1 ಕೆ.ಜಿ. ಪ್ಯಾಕೆಟ್",
    seller: "ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"
  },
  "sapling-mango": {
    name: "ಮಾವು ಕಸಿ ಸಸಿ",
    desc: "ಕಸಿ ಮಾಡಿದ ಮಾವಿನ ಸಸಿ. ಖರೀದಿಸುವ ಮೊದಲು ತಳಿಯನ್ನು ಪರಿಶೀಲಿಸಿ.",
    unit: "ಪ್ರತಿ ಸಸಿ",
    seller: "ಡೆಮೊ ನರ್ಸರಿ"
  },
  "sapling-coconut": {
    name: "ತೆಂಗಿನ ಸಸಿ",
    desc: "ನರ್ಸರಿಯಲ್ಲಿ ಬೆಳೆಸಿದ ತೆಂಗಿನ ಸಸಿ.",
    unit: "ಪ್ರತಿ ಸಸಿ",
    seller: "ಡೆಮೊ ನರ್ಸರಿ"
  },
  "sapling-banana": {
    name: "ಬಾಳೆ ಅಂಗಾಂಶ ಕೃಷಿ ಸಸಿ",
    desc: "ಸ್ಥಳೀಯ ಹವಾಮಾನಕ್ಕೆ ಸೂಕ್ತವಾದ ಅಂಗಾಂಶ ಕೃಷಿ ಬಾಳೆ ಸಸಿ.",
    unit: "ಪ್ರತಿ ಗಿಡ",
    seller: "ಡೆಮೊ ನರ್ಸರಿ"
  },
  "fert-compost": {
    name: "ಸಾವಯವ ಕಾಂಪೋಸ್ಟ್ ಗೊಬ್ಬರ",
    desc: "ಮಣ್ಣಿನ ಗುಣಮಟ್ಟ ಸುಧಾರಿಸಲು ಸಾವಯವ ಗೊಬ್ಬರ.",
    unit: "25 ಕೆ.ಜಿ. ಚೀಲ",
    seller: "ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"
  },
  "tool-sprayer": {
    name: "ಕೈಚಾಲಿತ ಸಿಂಪಡಣೆ ಯಂತ್ರ",
    desc: "ಸಾಮಾನ್ಯ ಕೃಷಿ ಬಳಕೆಯ ಕೈಚಾಲಿತ ಸಿಂಪಡಣೆ ಯಂತ್ರ.",
    unit: "ಪ್ರತಿ ಯಂತ್ರ",
    seller: "ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"
  },
  "tool-hoe": {
    name: "ಕೃಷಿ ಗುದ್ದಲಿ",
    desc: "ಕಳೆ ತೆಗೆಯಲು ಮತ್ತು ಮಣ್ಣಿನ ಕೆಲಸಕ್ಕೆ ಕೈ ಉಪಕರಣ.",
    unit: "ಪ್ರತಿ ಉಪಕರಣ",
    seller: "ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"
  },
  "irrigation-drip": {
    name: "ಹನಿ ನೀರಾವರಿ ಕಿಟ್",
    desc: "ಸಣ್ಣ ಜಮೀನಿಗೆ ಹನಿ ನೀರಾವರಿ ಆರಂಭಿಕ ಕಿಟ್.",
    unit: "ಪ್ರತಿ ಕಿಟ್",
    seller: "ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"
  },
  "pump-water": {
    name: "ಪೋರ್ಟಬಲ್ ನೀರಿನ ಪಂಪ್",
    desc: "ಕೃಷಿ ಬಳಕೆಯ ನೀರಿನ ಪಂಪ್. ಖರೀದಿಸುವ ಮೊದಲು ಸಾಮರ್ಥ್ಯ ಪರಿಶೀಲಿಸಿ.",
    unit: "ಪ್ರತಿ ಪಂಪ್",
    seller: "ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"
  }
};

const SHOP_CATEGORY_KN = {
  Seeds: "ಬೀಜಗಳು",
  Saplings: "ಸಸಿಗಳು",
  Fertilizers: "ಗೊಬ್ಬರಗಳು",
  Equipment: "ಕೃಷಿ ಉಪಕರಣಗಳು",
  Irrigation: "ನೀರಾವರಿ"
};




async function loadShopItems(){
 const params=new URLSearchParams({category:$("#shop-category").value,q:$("#shop-search").value.trim()});
 const data=await api("/api/user/shop-items?"+params);
 const kn=LANG==="kn";
 const translated={
  "seed-ragi":["ಪ್ರಮಾಣೀಕೃತ ರಾಗಿ ಬೀಜಗಳು","ಬಿತ್ತನೆಗಾಗಿ ಪ್ರಮಾಣೀಕೃತ ರಾಗಿ ಬೀಜಗಳು. ಸ್ಥಳೀಯವಾಗಿ ಶಿಫಾರಸು ಮಾಡಿದ ತಳಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.","1 ಕೆ.ಜಿ. ಪ್ಯಾಕೆಟ್","ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"],
  "seed-tomato":["ಟೊಮೆಟೊ ಬೀಜಗಳು","ನರ್ಸರಿಯಲ್ಲಿ ಸಸಿ ಬೆಳೆಸಲು ತರಕಾರಿ ಬೀಜಗಳು. ತಳಿ ಮತ್ತು ಋತುವನ್ನು ಪರಿಶೀಲಿಸಿ.","10 ಗ್ರಾಂ ಪ್ಯಾಕೆಟ್","ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"],
  "seed-cowpea":["ಅಲಸಂದೆ ಬೀಜಗಳು","ಕಡಿಮೆ ಅವಧಿಯ ದ್ವಿದಳ ಧಾನ್ಯ ಬೆಳೆಗೆ ಅಲಸಂದೆ ಬೀಜಗಳು.","1 ಕೆ.ಜಿ. ಪ್ಯಾಕೆಟ್","ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"],
  "sapling-mango":["ಮಾವು ಕಸಿ ಸಸಿ","ಕಸಿ ಮಾಡಿದ ಮಾವಿನ ಸಸಿ. ಖರೀದಿಸುವ ಮೊದಲು ತಳಿಯನ್ನು ಪರಿಶೀಲಿಸಿ.","ಪ್ರತಿ ಸಸಿ","ಡೆಮೊ ನರ್ಸರಿ"],
  "sapling-coconut":["ತೆಂಗಿನ ಸಸಿ","ನರ್ಸರಿಯಲ್ಲಿ ಬೆಳೆಸಿದ ತೆಂಗಿನ ಸಸಿ.","ಪ್ರತಿ ಸಸಿ","ಡೆಮೊ ನರ್ಸರಿ"],
  "sapling-banana":["ಬಾಳೆ ಅಂಗಾಂಶ ಕೃಷಿ ಸಸಿ","ಸ್ಥಳೀಯ ಹವಾಮಾನಕ್ಕೆ ಸೂಕ್ತವಾದ ಅಂಗಾಂಶ ಕೃಷಿ ಬಾಳೆ ಸಸಿ.","ಪ್ರತಿ ಗಿಡ","ಡೆಮೊ ನರ್ಸರಿ"],
  "fert-compost":["ಸಾವಯವ ಕಾಂಪೋಸ್ಟ್ ಗೊಬ್ಬರ","ಮಣ್ಣಿನ ಗುಣಮಟ್ಟ ಸುಧಾರಿಸಲು ಸಾವಯವ ಗೊಬ್ಬರ.","25 ಕೆ.ಜಿ. ಚೀಲ","ಡೆಮೊ ಕೃಷಿ ಸರಬರಾಜು"],
  "tool-sprayer":["ಕೈಚಾಲಿತ ಸಿಂಪಡಣೆ ಯಂತ್ರ","ಸಾಮಾನ್ಯ ಕೃಷಿ ಬಳಕೆಯ ಕೈಚಾಲಿತ ಸಿಂಪಡಣೆ ಯಂತ್ರ.","ಪ್ರತಿ ಯಂತ್ರ","ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"],
  "tool-hoe":["ಕೃಷಿ ಗುದ್ದಲಿ","ಕಳೆ ತೆಗೆಯಲು ಮತ್ತು ಮಣ್ಣಿನ ಕೆಲಸಕ್ಕೆ ಕೈ ಉಪಕರಣ.","ಪ್ರತಿ ಉಪಕರಣ","ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"],
  "irrigation-drip":["ಹನಿ ನೀರಾವರಿ ಕಿಟ್","ಸಣ್ಣ ಜಮೀನಿಗೆ ಹನಿ ನೀರಾವರಿ ಆರಂಭಿಕ ಕಿಟ್.","ಪ್ರತಿ ಕಿಟ್","ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"],
  "pump-water":["ಪೋರ್ಟಬಲ್ ನೀರಿನ ಪಂಪ್","ಕೃಷಿ ಬಳಕೆಯ ನೀರಿನ ಪಂಪ್. ಖರೀದಿಸುವ ಮೊದಲು ಸಾಮರ್ಥ್ಯ ಪರಿಶೀಲಿಸಿ.","ಪ್ರತಿ ಪಂಪ್","ಡೆಮೊ ಉಪಕರಣ ಅಂಗಡಿ"]
 };
 const categories={Seeds:"ಬೀಜಗಳು",Saplings:"ಸಸಿಗಳು",Fertilizers:"ಗೊಬ್ಬರಗಳು",Equipment:"ಕೃಷಿ ಉಪಕರಣಗಳು",Irrigation:"ನೀರಾವರಿ"};
 const notice=kn?"ಸೂಚನೆ: ಇವು ಮಾದರಿ ಬೆಲೆಗಳು ಮಾತ್ರ. ಖರೀದಿಸುವ ಮೊದಲು ದಾಸ್ತಾನು, ಮಾರಾಟಗಾರ, ವಿತರಣೆ ಮತ್ತು ಅಂತಿಮ ಬೆಲೆಯನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.":data.notice;
 $("#shop-items").innerHTML=data.items.length?data.items.map(item=>{
   const tr=translated[item.id]||[];
   const name=kn?(tr[0]||item.name):item.name;
   const desc=kn?(tr[1]||item.description):item.description;
   const unit=kn?(tr[2]||item.unit):item.unit;
   const seller=kn?(tr[3]||item.seller):item.seller;
   const category=kn?(categories[item.category]||item.category):item.category;
   return `<div class="card"><div class="row spread"><span class="badge">${esc(category)}</span><b>${inr(item.indicative_price)}</b></div>
    <h3 style="margin-top:.65rem">${esc(name)}</h3><p class="small muted">${esc(desc)}</p>
    <p class="small">${t("pack_label")}: ${esc(unit)} · ${t("seller_label")}: ${esc(seller)}</p>
    <button class="btn block" data-shop-request="${esc(item.id)}">${t("request_item")}</button></div>`;
 }).join(""):`<div class="empty">${t("no_items")}</div>`;
 $("#shop-items").insertAdjacentHTML("beforeend",`<p class="small muted">${esc(notice)}</p>`);
 $$('[data-shop-request]').forEach(button=>button.onclick=async()=>{
   const item=data.items.find(x=>x.id===button.dataset.shopRequest);
   const quantity=prompt(`${t("quantity_prompt")} — ${kn?(translated[item.id]?.[0]||item.name):item.name} (${kn?(translated[item.id]?.[2]||item.unit):item.unit}):`,"1");
   if(quantity===null)return;
   if(!Number.isFinite(Number(quantity))||Number(quantity)<=0){toast(t("valid_quantity"),true);return;}
   const message=prompt(t("optional_note"),"")||"";
   try{const result=await api("/api/user/shop-requests",{method:"POST",body:{item_id:item.id,quantity,message}});toast(kn?t("request_sent"):result.message);loadShopRequests();}
   catch(error){toast(error.message,true);}
 });
}
async function loadShopRequests(){
 const data=await api("/api/user/shop-requests");
 const kn=LANG==="kn";
 const statusMap={request_sent:"ವಿನಂತಿ ಕಳುಹಿಸಲಾಗಿದೆ",contacted:"ಸಂಪರ್ಕಿಸಲಾಗಿದೆ",unavailable:"ಲಭ್ಯವಿಲ್ಲ",fulfilled:"ಪೂರೈಸಲಾಗಿದೆ"};
 $("#shop-requests").innerHTML=data.requests.length?data.requests.map(r=>`<div class="banner" style="margin:.5rem 0"><b>${esc(kn?(({"Ragi certified seeds":"ಪ್ರಮಾಣೀಕೃತ ರಾಗಿ ಬೀಜಗಳು","Tomato seeds":"ಟೊಮೆಟೊ ಬೀಜಗಳು","Cowpea seeds":"ಅಲಸಂದೆ ಬೀಜಗಳು","Mango graft sapling":"ಮಾವು ಕಸಿ ಸಸಿ","Coconut sapling":"ತೆಂಗಿನ ಸಸಿ","Banana tissue-culture plant":"ಬಾಳೆ ಅಂಗಾಂಶ ಕೃಷಿ ಸಸಿ","Organic compost":"ಸಾವಯವ ಕಾಂಪೋಸ್ಟ್ ಗೊಬ್ಬರ","Manual garden sprayer":"ಕೈಚಾಲಿತ ಸಿಂಪಡಣೆ ಯಂತ್ರ","Farm hand hoe":"ಕೃಷಿ ಗುದ್ದಲಿ","Drip irrigation starter kit":"ಹನಿ ನೀರಾವರಿ ಕಿಟ್","Portable water pump":"ಪೋರ್ಟಬಲ್ ನೀರಿನ ಪಂಪ್"})[r.item_name]||r.item_name):r.item_name)}</b> × ${esc(r.quantity)} ${esc(r.unit||"")} · ${esc(kn?(statusMap[r.status]||r.status):r.status)}${r.admin_note?`<div class="small">${esc(r.admin_note)}</div>`:""}</div>`).join(""):`<div class="empty">${t("no_requests")}</div>`;
}
$("#shop-refresh").addEventListener("click",()=>loadShopItems().catch(e=>toast(e.message,true)));
$("#shop-category").addEventListener("change",()=>loadShopItems().catch(e=>toast(e.message,true)));
$("#shop-search").addEventListener("input",()=>{clearTimeout(window._shopSearchTimer);window._shopSearchTimer=setTimeout(()=>loadShopItems().catch(e=>toast(e.message,true)),250);});
const originalFarmerNav=$("#nav").onclick;
$("#nav").addEventListener("click",event=>{
 const button=event.target.closest("button");if(!button)return;
 if(button.dataset.tab==="store"){loadShopItems().catch(e=>toast(e.message,true));loadShopRequests().catch(e=>toast(e.message,true));}
 if(button.dataset.tab==="market"){
   const select=$("#m-crop");
   if(select&&!select.dataset.loaded){select.innerHTML=META.crops.map(x=>`<option>${esc(x.name)}</option>`).join("")+'<option value="__other__">Other…</option>';select.dataset.loaded="1";}
 }
});

$("#m-crop").addEventListener("change",()=>{const show=$("#m-crop").value==="__other__";$("#m-crop-other").classList.toggle("hidden",!show);if(show)$("#m-crop-other").focus();});
