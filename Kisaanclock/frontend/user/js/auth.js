applyI18n();
if (localStorage.getItem(TOKEN_KEY)) api("/api/user/me").then(() => location.href = "dashboard.html").catch(() => {});

const showTab = reg => {
  $("#login-form").classList.toggle("hidden", reg); $("#register-form").classList.toggle("hidden", !reg);
  $("#tab-login").classList.toggle("on", !reg); $("#tab-register").classList.toggle("on", reg);
};
$("#tab-login").onclick = () => showTab(false);
$("#tab-register").onclick = () => showTab(true);
$("#fill-demo").onclick = () => { showTab(false); $("#l-email").value = "farmer@kisaanclock.com"; $("#l-pass").value = "farmer123"; };

let districts = [];
api("/api/meta", { auth: false }).then(m => {
  districts = m.districts;
  $("#r-district").innerHTML = districts.map(d => `<option>${esc(d.name)}</option>`).join("");
  fillTaluk();
}).catch(e => toast(e.message, true));
function fillTaluk() {
  const d = districts.find(x => x.name === $("#r-district").value);
  $("#r-taluk").innerHTML = (d ? d.taluks : []).map(x => `<option>${esc(x)}</option>`).join("");
}
$("#r-district").onchange = fillTaluk;

const done = r => { localStorage.setItem(TOKEN_KEY, r.token); location.href = "dashboard.html"; };
$("#login-form").onsubmit = e => { e.preventDefault(); withBusy(e.submitter, async () => done(await api("/api/user/login", { method: "POST", auth: false, body: { email: $("#l-email").value, password: $("#l-pass").value } }))); };
$("#register-form").onsubmit = e => {
  e.preventDefault();
  withBusy(e.submitter, async () => done(await api("/api/user/register", { method: "POST", auth: false, body: {
    name: $("#r-name").value, email: $("#r-email").value, phone: $("#r-phone").value, password: $("#r-pass").value,
    district: $("#r-district").value, taluk: $("#r-taluk").value } })));
};
