"""Admin-facing API (role = admin). Separate login, separate token role."""
import csv, datetime, io
from core import route, db, rows, need, ApiError, hash_password, check_password, make_token


@route("POST", "/api/admin/login")
def login(req):
    b = req.json
    need(b, "email", "password")
    con = db()
    r = con.execute("SELECT * FROM users WHERE email=? AND role='admin'", (b["email"].lower(),)).fetchone()
    con.close()
    if not r or not check_password(b["password"], r["password_hash"]):
        raise ApiError(401, "Wrong admin email or password")
    return {"token": make_token(r["id"], "admin", 60 * 60 * 8), "admin": {"id": r["id"], "name": r["name"], "email": r["email"]}}


@route("GET", "/api/admin/me", "admin")
def me(req):
    return {"admin": {"id": req.user["id"], "name": req.user["name"], "email": req.user["email"]}}


@route("GET", "/api/admin/stats", "admin")
def stats(req):
    con = db()
    s = {
        "farmers": con.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        "plans": con.execute("SELECT COUNT(*) FROM plans").fetchone()[0],
        "price_records": con.execute("SELECT COUNT(*) FROM prices").fetchone()[0],
        "crops": con.execute("SELECT COUNT(*) FROM crops").fetchone()[0],
        "real_intentions": con.execute("SELECT COUNT(*) FROM intentions WHERE simulated=0").fetchone()[0],
        "simulated_intentions": con.execute("SELECT COUNT(*) FROM intentions WHERE simulated=1").fetchone()[0],
        "top_crops": rows(con, "SELECT crop, COUNT(*) n FROM plans GROUP BY crop ORDER BY n DESC LIMIT 6"),
        "signups": rows(con, "SELECT substr(created_at,1,10) day, COUNT(*) n FROM users WHERE role='user' GROUP BY day ORDER BY day DESC LIMIT 14"),
    }
    con.close()
    return s


# ---- farmers ----
@route("GET", "/api/admin/users", "admin")
def users(req):
    con = db()
    u = rows(con, "SELECT u.id,u.name,u.email,u.phone,u.district,u.taluk,u.created_at,(SELECT COUNT(*) FROM plans p WHERE p.user_id=u.id) plans "
                  "FROM users u WHERE role='user' ORDER BY u.id DESC")
    con.close()
    return {"users": u}


@route("DELETE", "/api/admin/users/<uid>", "admin")
def del_user(req):
    con = db()
    con.execute("DELETE FROM plans WHERE user_id=?", (req.params["uid"],))
    con.execute("DELETE FROM users WHERE id=? AND role='user'", (req.params["uid"],))
    con.commit(); con.close()
    return {"ok": True}


# ---- crops ----
@route("GET", "/api/admin/crops", "admin")
def crops(req):
    con = db()
    c = rows(con, "SELECT * FROM crops ORDER BY name")
    con.close()
    return {"crops": c}


@route("POST", "/api/admin/crops", "admin")
def save_crop(req):
    b = req.json
    need(b, "name", "duration_days")
    con = db()
    exists = con.execute("SELECT id FROM crops WHERE name=?", (b["name"],)).fetchone()
    vals = (b.get("name_kn", ""), int(b["duration_days"]), float(b.get("yield_q_per_acre") or 0), float(b.get("spoilage_pct_per_day") or 0))
    if exists:
        con.execute("UPDATE crops SET name_kn=?,duration_days=?,yield_q_per_acre=?,spoilage_pct_per_day=? WHERE name=?", vals + (b["name"],))
    else:
        con.execute("INSERT INTO crops(name_kn,duration_days,yield_q_per_acre,spoilage_pct_per_day,name) VALUES(?,?,?,?,?)", vals + (b["name"],))
    con.commit(); con.close()
    return {"ok": True}


@route("GET", "/api/admin/tasks/<crop>", "admin")
def get_tasks(req):
    con = db()
    t = rows(con, "SELECT * FROM crop_tasks WHERE crop=? ORDER BY day_from", (req.params["crop"],))
    con.close()
    return {"tasks": t}


@route("POST", "/api/admin/tasks", "admin")
def add_task(req):
    b = req.json
    need(b, "crop", "day_from", "title")
    con = db()
    con.execute("INSERT INTO crop_tasks(crop,day_from,title,title_kn) VALUES(?,?,?,?)", (b["crop"], int(b["day_from"]), b["title"], b.get("title_kn", "")))
    con.commit(); con.close()
    return {"ok": True}


@route("DELETE", "/api/admin/tasks/<tid>", "admin")
def del_task(req):
    con = db()
    con.execute("DELETE FROM crop_tasks WHERE id=?", (req.params["tid"],))
    con.commit(); con.close()
    return {"ok": True}


# ---- price data ----
@route("GET", "/api/admin/prices", "admin")
def prices(req):
    con = db()
    p = rows(con, "SELECT crop,district,mandi,COUNT(*) records,MIN(date) first_date,MAX(date) last_date,ROUND(AVG(modal_price)) avg_price "
                  "FROM prices GROUP BY crop,district,mandi ORDER BY crop,district,mandi")
    con.close()
    return {"series": p}


@route("POST", "/api/admin/prices/upload", "admin")
def upload(req):
    """JSON body: {csv: '<text>'}. Columns: crop,district,mandi,date,modal_price,arrivals (date = YYYY-MM-DD)."""
    need(req.json, "csv")
    reader = csv.DictReader(io.StringIO(req.json["csv"]))
    cols = {c.strip().lower() for c in (reader.fieldnames or [])}
    missing = {"crop", "district", "mandi", "date", "modal_price"} - cols
    if missing:
        raise ApiError(400, "Missing columns: " + ", ".join(sorted(missing)))
    ok, bad = 0, []
    con = db()
    for i, row in enumerate(reader, start=2):
        r = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        try:
            datetime.date.fromisoformat(r["date"])
            con.execute("INSERT INTO prices(crop,district,mandi,date,modal_price,arrivals) VALUES(?,?,?,?,?,?)",
                        (r["crop"], r["district"], r["mandi"], r["date"], float(r["modal_price"]), float(r.get("arrivals") or 0)))
            ok += 1
        except Exception:
            bad.append(i)
    con.commit(); con.close()
    return {"inserted": ok, "skipped_rows": bad[:20], "skipped": len(bad)}


@route("DELETE", "/api/admin/prices", "admin")
def delete_series(req):
    need(req.json, "crop", "district", "mandi")
    b = req.json
    con = db()
    con.execute("DELETE FROM prices WHERE crop=? AND district=? AND mandi=?", (b["crop"], b["district"], b["mandi"]))
    con.commit(); con.close()
    return {"ok": True}


# ---- intentions & admins ----
@route("GET", "/api/admin/intentions", "admin")
def intentions(req):
    con = db()
    d = rows(con, "SELECT district,month,crop,COUNT(*) n,SUM(simulated) simulated FROM intentions GROUP BY district,month,crop ORDER BY month,district,n DESC")
    con.close()
    return {"intentions": d}


@route("GET", "/api/admin/admins", "admin")
def admins(req):
    con = db()
    a = rows(con, "SELECT id,name,email,created_at FROM users WHERE role='admin'")
    con.close()
    return {"admins": a}


@route("POST", "/api/admin/admins", "admin")
def add_admin(req):
    b = req.json
    need(b, "name", "email", "password")
    if len(b["password"]) < 8:
        raise ApiError(400, "Admin password must be at least 8 characters")
    con = db()
    if con.execute("SELECT 1 FROM users WHERE email=?", (b["email"].lower(),)).fetchone():
        con.close(); raise ApiError(409, "Email already used")
    con.execute("INSERT INTO users(name,email,phone,password_hash,role) VALUES(?,?,?,?,'admin')", (b["name"], b["email"].lower(), "", hash_password(b["password"])))
    con.commit(); con.close()
    return {"ok": True}
