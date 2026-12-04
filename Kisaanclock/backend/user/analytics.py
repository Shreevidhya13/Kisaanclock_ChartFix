"""All the maths is plain Python. Nothing here is a forecast: it summarises past years."""
import datetime, statistics
from core import db, rows, ApiError


def iso_week(date_str):
    return min(datetime.date.fromisoformat(date_str).isocalendar()[1], 52)


def wrap(w):
    return (w - 1) % 52 + 1


def crop_info(con, crop):
    r = rows(con, "SELECT * FROM crops WHERE name=?", (crop,))
    if not r:
        raise ApiError(404, f"Unknown crop '{crop}'")
    return r[0]


def load_series(con, crop, district, mandi=None):
    sql = "SELECT mandi,date,modal_price,arrivals FROM prices WHERE crop=? AND district=?"
    args = [crop, district]
    if mandi:
        sql += " AND mandi=?"
        args.append(mandi)
    data = rows(con, sql + " ORDER BY date", args)
    if not data:
        raise ApiError(404, f"No price history for {crop} in {district}. Ask the admin to upload data, or pick another crop/district.")
    for d in data:
        d["week"] = iso_week(d["date"])
        d["year"] = int(d["date"][:4])
    return data


def _estimate_rows(crop, district):
    """Indicative weekly series from the crop's seasonal parameters (used only when no real records exist)."""
    import math, random, zlib
    import db as seeddb
    meta = next((c for c in seeddb.CROPS if c[0] == crop), None)
    peak, amp, base = (meta[5], meta[6], meta[7]) if meta else (26, 0.15, 3000)
    rnd = random.Random(zlib.crc32(f"{crop}|{district}".encode()))
    local = 1 + rnd.uniform(-0.06, 0.06)
    last_year = datetime.date.today().year - 1
    out = []
    for year in range(last_year - 3, last_year + 1):
        shock = rnd.uniform(-0.08, 0.08)
        d = datetime.date(year, 1, 4)
        d -= datetime.timedelta(days=d.weekday())
        while d.year <= year and d <= datetime.date(year, 12, 28):
            week = min(d.isocalendar()[1], 52)
            season = math.cos(2 * math.pi * (week - peak) / 52)
            price = base * local * (1 + amp * season + shock + rnd.uniform(-0.03, 0.03))
            arrivals = 400 * (1 - 0.45 * season) * (1 + rnd.uniform(-0.08, 0.08))
            out.append({"mandi": f"{district} (estimate)", "date": d.isoformat(), "modal_price": round(price, 1),
                        "arrivals": round(max(arrivals, 20), 1), "week": week, "year": year})
            d += datetime.timedelta(days=7)
    return out


def load_series_any(con, crop, district):
    """(records, source): source is 'district' (real), 'state' (same crop, other districts) or 'model' (estimate)."""
    try:
        return load_series(con, crop, district), "district"
    except ApiError as error:
        if error.status != 404:
            raise
    data = rows(con, "SELECT mandi,date,modal_price,arrivals FROM prices WHERE crop=? ORDER BY date", [crop])
    if data:
        for d in data:
            d["week"] = iso_week(d["date"]); d["year"] = int(d["date"][:4])
        return data, "state"
    return _estimate_rows(crop, district), "model"


SOURCE_NOTE = {
    "district": "",
    "state": "No price records for this crop in this district, so records for the same crop from other districts were used.",
    "model": "No market-price records exist for this crop yet. These numbers are an INDICATIVE ESTIMATE, not real market data.",
}


def weekly(data, field):
    """week -> list of values (all years, all mandis)."""
    out = {w: [] for w in range(1, 53)}
    for d in data:
        out[d["week"]].append(d[field])
    return out


def window(by_week, week, span=1):
    # widen the window if those weeks have no records, so the average is never taken of an empty list
    for s in range(span, 7):
        vals = []
        for k in range(-s, s + 1):
            vals += by_week[wrap(week + k)]
        if vals:
            return vals
    return [v for w in by_week.values() for v in w]


def confidence(years, n):
    if years >= 4 and n >= 20:
        return "High"
    if years >= 3 and n >= 10:
        return "Medium"
    return "Low"


def planner(crop, district, acres=1.0, year=None):
    con = db()
    c = crop_info(con, crop)
    data, source = load_series_any(con, crop, district)
    con.close()
    by_price = weekly(data, "modal_price")
    years = sorted({d["year"] for d in data})
    overall = statistics.mean(d["modal_price"] for d in data)
    harvest_shift = round(c["duration_days"] / 7)
    year = year or datetime.date.today().year
    items = []
    for sow in range(1, 53):
        hw = wrap(sow + harvest_shift)
        vals = window(by_price, hw)
        avg = statistics.mean(vals)
        sow_date = datetime.date.fromisocalendar(year, sow, 1)
        items.append({
            "sow_week": sow, "sow_date": sow_date.isoformat(),
            "harvest_week": hw,
            "harvest_date": (sow_date + datetime.timedelta(days=c["duration_days"])).isoformat(),
            "avg": round(avg), "min": round(min(vals)), "max": round(max(vals)),
            "std": round(statistics.pstdev(vals)), "vs_average_pct": round((avg / overall - 1) * 100, 1),
            "est_income": round(avg * c["yield_q_per_acre"] * acres),
            "confidence": confidence(len(years), len(vals)) if source == "district" else "Low",
        })
    best = max(items, key=lambda i: i["avg"])
    worst = min(items, key=lambda i: i["avg"])
    return {
        "crop": crop, "district": district, "acres": acres, "duration_days": c["duration_days"],
        "yield_q_per_acre": c["yield_q_per_acre"], "years_used": years, "overall_avg": round(overall),
        "weeks": items, "best": best, "worst": worst,
        "data_source": source, "source_note": SOURCE_NOTE[source],
        "data_until": data[-1]["date"], "records": len(data),
        "disclaimer": "Based on past years' patterns, not a forecast or a price guarantee.",
    }


def glut(crop, district, harvest_week, taluk=None, month=None):
    con = db()
    load, source = load_series_any(con, crop, district)
    by_arr = weekly(load, "arrivals")
    years = sorted({d["year"] for d in load})
    overall = statistics.mean(d["arrivals"] for d in load)
    at = statistics.mean(window(by_arr, harvest_week))
    ratio = at / overall
    level = "High" if ratio >= 1.2 else "Medium" if ratio >= 1.05 else "Low"
    share = None
    where = "taluk = ?" if taluk else "1=1"
    args = [district, month] + ([taluk] if taluk else [])
    tot = rows(con, f"SELECT COUNT(*) n, SUM(simulated) sim FROM intentions WHERE district=? AND month=? AND {where}", args)[0]
    if tot["n"]:
        crop_n = rows(con, f"SELECT COUNT(*) n FROM intentions WHERE crop=? AND district=? AND month=? AND {where}", [crop] + args)[0]["n"]
        share = {"percent": round(100 * crop_n / tot["n"]), "farmers": tot["n"], "crop_farmers": crop_n,
                 "scope": taluk or district, "month": month, "simulated_fraction": round((tot["sim"] or 0) / tot["n"], 2)}
    con.close()
    if share and share["percent"] >= 45 and level == "Low":
        level = "Medium"
    if share and share["percent"] >= 45 and level == "Medium" and ratio >= 1.05:
        level = "High"
    return {"crop": crop, "district": district, "harvest_week": harvest_week, "level": level,
            "arrivals_ratio": round(ratio, 2), "years_used": years, "intentions": share,
            "data_source": source, "source_note": SOURCE_NOTE[source],
            "note": "Arrival volumes are compared with the yearly average. Intentions data from the app may include simulated demo entries."}


def sell_or_wait(crop, district, quantity_q, mandi_a, mandi_b, price_a=None, price_b=None,
                 transport_per_q=0.0, wait_days=5, today=None):
    con = db()
    c = crop_info(con, crop)
    sa = load_series(con, crop, district, mandi_a)
    sb = load_series(con, crop, district, mandi_b) if mandi_b else None
    con.close()
    latest_a = sa[-1]
    price_a = float(price_a) if price_a not in (None, "") else latest_a["modal_price"]
    price_b = float(price_b) if price_b not in (None, "") else (sb[-1]["modal_price"] if sb else None)
    quantity_q = float(quantity_q)
    transport_per_q = float(transport_per_q or 0)
    wait_days = int(wait_days or 0)
    today = today or datetime.date.today()
    wk = min(today.isocalendar()[1], 52)
    # historical change between this week and wait_days later, per year, at mandi A
    by_year = {}
    for d in sa:
        by_year.setdefault(d["year"], {})[d["week"]] = d["modal_price"]
    shift = max(round(wait_days / 7), 0)
    changes = []
    for y, wkp in by_year.items():
        w0, w1 = wrap(wk), wrap(wk + shift)
        if w0 in wkp and w1 in wkp and wkp[w0] > 0:
            changes.append(wkp[w1] / wkp[w0] - 1)
    avg_change = statistics.mean(changes) if changes else 0.0
    prob_better = (sum(1 for x in changes if x > 0) / len(changes)) if changes else None
    spoil_pct = min(c["spoilage_pct_per_day"] * wait_days, 100)
    exp_price = price_a * (1 + avg_change)
    now_total = quantity_q * price_a
    wait_total = quantity_q * (1 - spoil_pct / 100) * exp_price
    options = [{"key": "now", "label": f"Sell now at {mandi_a}", "price_per_q": round(price_a), "net_total": round(now_total),
                "detail": "No transport or spoilage assumed beyond your nearest mandi."}]
    if price_b is not None and mandi_b:
        net_b_q = price_b - transport_per_q
        options.append({"key": "far", "label": f"Sell at {mandi_b}", "price_per_q": round(price_b),
                        "net_per_q": round(net_b_q), "net_total": round(quantity_q * net_b_q),
                        "detail": f"Rs {round(price_b - price_a)}/q higher, but Rs {round(transport_per_q)}/q transport leaves Rs {round(net_b_q - price_a)}/q gain."})
    options.append({"key": "wait", "label": f"Store and wait {wait_days} days", "price_per_q": round(exp_price),
                    "net_total": round(wait_total), "spoilage_pct": round(spoil_pct, 1),
                    "prob_better_pct": None if prob_better is None else round(prob_better * 100),
                    "avg_change_pct": round(avg_change * 100, 1),
                    "detail": f"Past years: price was higher after this wait in {'n/a' if prob_better is None else round(prob_better*100)}% of years; spoilage about {round(spoil_pct,1)}%."})
    best = max(options, key=lambda o: o["net_total"])
    gain = best["net_total"] - now_total
    conf = confidence(len(changes), len(changes) * 4)
    return {"crop": crop, "district": district, "quantity_q": quantity_q, "price_date": latest_a["date"],
            "options": options, "best": best["key"], "gain_vs_now": round(gain), "confidence": conf,
            "years_used": sorted(by_year), "disclaimer": "Price history is from past years and the latest record in the database. This is not a price guarantee."}


def explain_text(kind, result, lang="en"):
    """Plain-language explanation built from numbers (no LLM needed)."""
    kn = lang == "kn"
    if kind == "planner":
        b, w = result["best"], result["worst"]
        if kn:
            return (f"{result['crop']} ಬೆಳೆಗೆ ವಾರ {b['sow_week']} ರಲ್ಲಿ ಬಿತ್ತಿದರೆ ಕೊಯ್ಲು ವಾರ {b['harvest_week']} ರಲ್ಲಿ ಬರುತ್ತದೆ; "
                    f"ಹಿಂದಿನ ವರ್ಷಗಳಲ್ಲಿ ಆ ವಾರದ ಸರಾಸರಿ ಬೆಲೆ ಕ್ವಿಂಟಲ್‌ಗೆ ₹{b['avg']}. ವಾರ {w['sow_week']} ರಲ್ಲಿ ಬಿತ್ತಿದರೆ ಸರಾಸರಿ ₹{w['avg']} ಮಾತ್ರ. "
                    "ಇದು ಹಿಂದಿನ ವರ್ಷಗಳ ಆಧಾರ, ಬೆಲೆಯ ಭರವಸೆ ಅಲ್ಲ.")
        return (f"Sowing {result['crop']} in week {b['sow_week']} puts harvest in week {b['harvest_week']}, when past years averaged Rs {b['avg']}/quintal. "
                f"Sowing in week {w['sow_week']} lands in a weaker window averaging Rs {w['avg']}. This is based on past years, not a forecast.")
    if kind == "glut":
        lv = result["level"]
        s = result["intentions"]
        if kn:
            t = f"ಕೊಯ್ಲು ಸಮಯದಲ್ಲಿ ಹೆಚ್ಚು ಪೂರೈಕೆಯ ಅಪಾಯ: {lv}. "
            if s:
                t += f"{s['scope']} ನಲ್ಲಿ {s['percent']}% ರೈತರು ಇದೇ ಬೆಳೆ ಯೋಜಿಸಿದ್ದಾರೆ. "
            return t + "ವೈವಿಧ್ಯ ಬೆಳೆ ಪರಿಗಣಿಸಿ."
        t = f"Chance of oversupply around your harvest week: {lv}. Arrivals are about {result['arrivals_ratio']}x the yearly average in that week. "
        if s:
            t += f"{s['percent']}% of app users in {s['scope']} plan this crop for {s['month']}. "
        return t + ("Consider diversifying or shifting the sowing date." if lv != "Low" else "Looks comfortable, but keep watching the mandi.")
    if kind == "sell":
        best = next(o for o in result["options"] if o["key"] == result["best"])
        if result["best"] == "now" or result["gain_vs_now"] <= 0:
            if kn:
                return "ಈ ಸಂಖ್ಯೆಗಳ ಪ್ರಕಾರ ಈಗಲೇ ಮಾರುವುದು ಉತ್ತಮ; ದೂರದ ಮಂಡಿ ಅಥವಾ ಕಾಯುವುದರಿಂದ ಲಾಭ ಕಾಣುತ್ತಿಲ್ಲ. ಇದು ಬೆಲೆಯ ಭರವಸೆ ಅಲ್ಲ."
            return ("On these numbers, selling now is best: the farther mandi or waiting does not beat it after transport and spoilage. "
                    "It is not a price guarantee.")
        if kn:
            return f"ಉತ್ತಮ ಆಯ್ಕೆ: {best['label']}. ಈಗ ಮಾರುವುದಕ್ಕಿಂತ ಸುಮಾರು ₹{result['gain_vs_now']} ಹೆಚ್ಚು ಸಿಗಬಹುದು. ಇದು ಬೆಲೆಯ ಭರವಸೆ ಅಲ್ಲ."
        return (f"Best option on these numbers: {best['label']}, about Rs {result['gain_vs_now']} better than selling now for your quantity. "
                "Transport and spoilage are included. It is not a price guarantee.")
    return ""
