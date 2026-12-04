"""Farmer-facing API (role = user)."""
import datetime, re
from core import route, db, rows, need, ApiError, hash_password, check_password, make_token
from user import analytics as A, assistant

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def public_user(u):
    return {k: u[k] for k in ("id", "name", "email", "phone", "district", "taluk", "role")}


@route("GET", "/api/meta")
def meta(req):
    con = db()
    districts = rows(con, "SELECT * FROM districts ORDER BY name")
    for d in districts:
        d["taluks"] = d["taluks"].split(",") if d["taluks"] else []
    out = {"districts": districts, "crops": rows(con, "SELECT name,name_kn,duration_days,yield_q_per_acre,spoilage_pct_per_day FROM crops ORDER BY name"),
           "series": rows(con, "SELECT crop,district,mandi,COUNT(*) records,MAX(date) last_date FROM prices GROUP BY crop,district,mandi"),
           "llm": assistant.llm_available()}
    con.close()
    return out


# ---------- auth ----------
@route("POST", "/api/user/register")
def register(req):
    b = req.json
    need(b, "name", "email", "password")
    if not EMAIL.match(b["email"]):
        raise ApiError(400, "Enter a valid email")
    if len(b["password"]) < 6:
        raise ApiError(400, "Password must be at least 6 characters")
    con = db()
    if con.execute("SELECT 1 FROM users WHERE email=?", (b["email"].lower(),)).fetchone():
        con.close(); raise ApiError(409, "This email is already registered")
    cur = con.execute("INSERT INTO users(name,email,phone,password_hash,role,district,taluk) VALUES(?,?,?,?,'user',?,?)",
                      (b["name"].strip(), b["email"].lower(), b.get("phone", ""), hash_password(b["password"]), b.get("district"), b.get("taluk")))
    con.commit()
    u = dict(con.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone())
    con.close()
    return {"token": make_token(u["id"], "user"), "user": public_user(u)}


@route("POST", "/api/user/login")
def login(req):
    b = req.json
    need(b, "email", "password")
    con = db()
    r = con.execute("SELECT * FROM users WHERE email=? AND role='user'", (b["email"].lower(),)).fetchone()
    con.close()
    if not r or not check_password(b["password"], r["password_hash"]):
        raise ApiError(401, "Wrong email or password")
    return {"token": make_token(r["id"], "user"), "user": public_user(dict(r))}


@route("GET", "/api/user/me", "user")
def me(req):
    return {"user": public_user(req.user)}


# ---------- feature 1: harvest-window planner ----------
@route("GET", "/api/user/planner", "user")
def planner(req):
    crop, district = req.q("crop"), req.q("district")
    if not crop or not district:
        raise ApiError(400, "crop and district are required")
    lang = req.q("lang", "en")
    res = A.planner(crop, district, float(req.q("acres", 1) or 1))
    text = A.explain_text("planner", res, lang)
    res["explanation"] = assistant.polish(text, lang) if assistant.llm_available() else text
    res["why"] = {"data": f"{res['records']} weekly mandi records", "years": res["years_used"], "latest": res["data_until"],
                  "method": "Harvest week = sowing week + crop duration. We average prices of that week (+/- 1 week) across past years.",
                  "source": "Agmarknet / data.gov.in style mandi data uploaded by admin (demo data until replaced)"}
    return res


# ---------- feature 2: glut-risk meter & sowing intentions ----------
@route("GET", "/api/user/glut", "user")
def glut(req):
    crop, district = req.q("crop"), req.q("district")
    if not crop or not district:
        raise ApiError(400, "crop and district are required")
    hw = int(req.q("harvest_week", 1))
    month = req.q("month") or datetime.date.today().strftime("%Y-%m")
    lang = req.q("lang", "en")
    res = A.glut(crop, district, hw, req.q("taluk") or None, month)
    text = A.explain_text("glut", res, lang)
    res["explanation"] = assistant.polish(text, lang) if assistant.llm_available() else text
    res["why"] = {"data": "Weekly mandi arrivals compared to the yearly average, plus app users' sowing intentions", "years": res["years_used"]}
    return res


@route("POST", "/api/user/intention", "user")
def intention(req):
    b = req.json
    need(b, "crop", "district", "month")
    con = db()
    con.execute("INSERT INTO intentions(user_id,crop,district,taluk,month,simulated) VALUES(?,?,?,?,?,0)",
                (req.user["id"], b["crop"], b["district"], b.get("taluk"), b["month"]))
    con.commit(); con.close()
    return {"ok": True}


# ---------- feature 3: sell or wait ----------
@route("POST", "/api/user/sell", "user")
def sell(req):
    b = req.json
    need(b, "crop", "district", "quantity_q", "mandi_a")
    lang = b.get("lang", "en")
    res = A.sell_or_wait(b["crop"], b["district"], b["quantity_q"], b["mandi_a"], b.get("mandi_b"),
                         b.get("price_a"), b.get("price_b"), b.get("transport_per_q", 0), b.get("wait_days", 5))
    text = A.explain_text("sell", res, lang)
    res["explanation"] = assistant.polish(text, lang) if assistant.llm_available() else text
    res["why"] = {"data": "Latest mandi record (or prices you typed) + past-year price moves for the same weeks", "years": res["years_used"],
                  "latest": res["price_date"]}
    return res


# ---------- feature 4: tasks + plans ----------
def tasks_for(crop, sow_date):
    con = db()
    c = A.crop_info(con, crop)
    t = rows(con, "SELECT day_from,title,title_kn FROM crop_tasks WHERE crop=? ORDER BY day_from", (crop,))
    con.close()
    sow = datetime.date.fromisoformat(sow_date)
    today = datetime.date.today()
    day = (today - sow).days
    out = []
    for x in t:
        due = sow + datetime.timedelta(days=x["day_from"])
        status = "done" if due < today - datetime.timedelta(days=3) else "now" if abs((due - today).days) <= 3 else "upcoming"
        out.append({**x, "due": due.isoformat(), "status": status})
    return {"crop": crop, "sow_date": sow_date, "days_since_sowing": day,
            "harvest_date": (sow + datetime.timedelta(days=c["duration_days"])).isoformat(), "tasks": out,
            "source_note": "Sample package of practices. Verify with your nearest KVK or agricultural university."}


@route("GET", "/api/user/tasks", "user")
def tasks(req):
    if not req.q("crop") or not req.q("sow_date"):
        raise ApiError(400, "crop and sow_date are required")
    return tasks_for(req.q("crop"), req.q("sow_date"))


@route("GET", "/api/user/plans", "user")
def plans(req):
    con = db()
    p = rows(con, "SELECT * FROM plans WHERE user_id=? ORDER BY sow_date DESC", (req.user["id"],))
    con.close()
    for x in p:
        try:
            x["tasks"] = tasks_for(x["crop"], x["sow_date"])
        except Exception:
            x["tasks"] = None
    return {"plans": p}


@route("POST", "/api/user/plans", "user")
def add_plan(req):
    b = req.json
    need(b, "crop", "district", "sow_date")
    try:
        d = datetime.date.fromisoformat(b["sow_date"])
    except ValueError:
        raise ApiError(400, "Invalid sowing date")
    con = db()
    con.execute("INSERT INTO plans(user_id,crop,district,sow_date,acres) VALUES(?,?,?,?,?)",
                (req.user["id"], b["crop"], b["district"], b["sow_date"], float(b.get("acres") or 1)))
    con.execute("INSERT INTO intentions(user_id,crop,district,taluk,month,simulated) VALUES(?,?,?,?,?,0)",
                (req.user["id"], b["crop"], b["district"], req.user.get("taluk"), d.strftime("%Y-%m")))
    con.commit(); con.close()
    return {"ok": True}


@route("DELETE", "/api/user/plans/<pid>", "user")
def del_plan(req):
    con = db()
    con.execute("DELETE FROM plans WHERE id=? AND user_id=?", (req.params["pid"], req.user["id"]))
    con.commit(); con.close()
    return {"ok": True}


# ---------- feature 5: trust layer / ask ----------
@route("POST", "/api/user/ask", "user")
def ask(req):
    need(req.json, "question")

    question = str(req.json["question"]).strip()

    if not question:
        raise ApiError(400, "Please enter a question.")

    if len(question) > 1000:
        raise ApiError(400, "Question is too long.")

    history = req.json.get("history", [])

    if not isinstance(history, list):
        history = []

    history = [
        item for item in history[-10:]
        if isinstance(item, dict)
        and item.get("role") in ("user", "model")
        and isinstance(item.get("text"), str)
    ]

    return assistant.ask(
        question=question,
        lang=req.json.get("lang", "en"),
        context=req.json.get("context", ""),
        history=history
    )


@route("POST", "/api/user/transcribe", "user")
def transcribe(req):
    need(req.json, "audio")
    audio = str(req.json.get("audio", ""))
    mime_type = str(req.json.get("mime_type", "audio/wav"))
    if mime_type != "audio/wav":
        raise ApiError(400, "Unsupported audio format. Please record again.")
    lang = "kn" if req.json.get("lang") == "kn" else "en"
    try:
        return {"transcript": assistant.transcribe_audio(audio, mime_type, lang)}
    except RuntimeError as error:
        raise ApiError(502, str(error))

# def ask(req):
#     need(req.json, "question")
#     return assistant.ask(req.json["question"][:500], req.json.get("lang", "en"), req.json.get("context", ""))
