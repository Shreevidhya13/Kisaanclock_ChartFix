// Shared helpers: API calls, auth token, toast, escaping.
const API = window.KC_API ?? (location.protocol === "file:" ? "http://localhost:8000" : "");
const TOKEN_KEY = "kc_admin_token";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const inr = n => "₹" + Math.round(n).toLocaleString("en-IN");

async function api(path, { method = "GET", body, auth = true } = {}) {
  const headers = { "Content-Type": "application/json" };
  const tok = localStorage.getItem(TOKEN_KEY);
  if (auth && tok) headers.Authorization = "Bearer " + tok;
  let res;
  try { res = await fetch(API + path, { method, headers, body: body ? JSON.stringify(body) : undefined }); }
  catch (e) { throw new Error("Cannot reach the server. Is the backend running? (python server.py)"); }
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && auth) { localStorage.removeItem(TOKEN_KEY); if (document.body.dataset.page === "app") location.href = "./"; }
  if (!res.ok) throw new Error(data.error || "Something went wrong");
  return data;
}

function toast(msg, isErr = false) {
  let t = $("#toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; document.body.appendChild(t); }
  t.textContent = msg; t.className = "show" + (isErr ? " err" : "");
  clearTimeout(toast._t); toast._t = setTimeout(() => t.className = "", 3500);
}

async function withBusy(btn, fn) {
  const old = btn.innerHTML; btn.disabled = true; btn.innerHTML = '<span class="spin"></span>';
  try { return await fn(); } catch (e) { toast(e.message, true); } finally { btn.disabled = false; btn.innerHTML = old; }
}
