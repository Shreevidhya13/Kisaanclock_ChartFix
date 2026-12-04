"""Schema + demo seed data. Run automatically on first start."""
import datetime, math, random
from core import db, hash_password

DISTRICTS = [
    ("Kolar", "ಕೋಲಾರ", 13.1357, 78.1294, ["Kolar", "Malur", "Srinivaspur", "Mulbagal", "Bangarapet"]),
    ("Hassan", "ಹಾಸನ", 13.0072, 76.1004, ["Hassan", "Arsikere", "Channarayapatna", "Belur", "Holenarasipur"]),
    ("Belagavi", "ಬೆಳಗಾವಿ", 15.8497, 74.4977, ["Belagavi", "Gokak", "Athani", "Bailhongal"]),
    ("Mandya", "ಮಂಡ್ಯ", 12.5218, 76.8951, ["Mandya", "Maddur", "Malavalli", "Pandavapura"]),
    ("Tumakuru", "ತುಮಕೂರು", 13.3379, 77.1173, ["Tumakuru", "Sira", "Tiptur", "Madhugiri"]),
    ("Chikkaballapur", "ಚಿಕ್ಕಬಳ್ಳಾಪುರ", 13.4355, 77.7315, ["Chikkaballapur", "Chintamani", "Gauribidanur"]),
    ("Dakshina Kannada", "ದಕ್ಷಿಣ ಕನ್ನಡ", 12.9141, 74.8560, ["Mangaluru", "Puttur", "Bantwal", "Belthangady"]),
    ("Bagalkot", "ಬಾಗಲಕೋಟೆ", 16.1850, 75.6961, ["Bagalkot", "Jamkhandi", "Mudhol", "Badami"]),
    ("Ballari", "ಬಳ್ಳಾರಿ", 15.1394, 76.9214, ["Ballari", "Siruguppa", "Hospet", "Sandur"]),
    ("Bengaluru Rural", "ಬೆಂಗಳೂರು ಗ್ರಾಮಾಂತರ", 13.2840, 77.6000, ["Devanahalli", "Doddaballapur", "Hoskote", "Nelamangala"]),
    ("Bengaluru Urban", "ಬೆಂಗಳೂರು ನಗರ", 12.9716, 77.5946, ["Bengaluru North", "Bengaluru South", "Bengaluru East", "Anekal"]),
    ("Bidar", "ಬೀದರ್", 17.9104, 77.5199, ["Bidar", "Basavakalyan", "Bhalki", "Aurad"]),
    ("Chamarajanagar", "ಚಾಮರಾಜನಗರ", 11.9261, 76.9437, ["Chamarajanagar", "Gundlupet", "Kollegal", "Yelandur"]),
    ("Chikkamagaluru", "ಚಿಕ್ಕಮಗಳೂರು", 13.3161, 75.7720, ["Chikkamagaluru", "Kadur", "Tarikere", "Mudigere"]),
    ("Chitradurga", "ಚಿತ್ರದುರ್ಗ", 14.2251, 76.3980, ["Chitradurga", "Hiriyur", "Holalkere", "Molakalmuru"]),
    ("Davanagere", "ದಾವಣಗೆರೆ", 14.4644, 75.9218, ["Davanagere", "Harihar", "Jagalur", "Channagiri"]),
    ("Dharwad", "ಧಾರವಾಡ", 15.4589, 75.0078, ["Dharwad", "Hubballi", "Kundgol", "Navalgund"]),
    ("Gadag", "ಗದಗ", 15.4315, 75.6350, ["Gadag", "Mundargi", "Nargund", "Ron"]),
    ("Haveri", "ಹಾವೇರಿ", 14.7951, 75.3991, ["Haveri", "Byadgi", "Ranebennur", "Hirekerur"]),
    ("Kalaburagi", "ಕಲಬುರಗಿ", 17.3297, 76.8343, ["Kalaburagi", "Afzalpur", "Aland", "Chincholi"]),
    ("Kodagu", "ಕೊಡಗು", 12.3375, 75.8069, ["Madikeri", "Virajpet", "Somwarpet"]),
    ("Koppal", "ಕೊಪ್ಪಳ", 15.3500, 76.1500, ["Koppal", "Gangavathi", "Kushtagi", "Yelburga"]),
    ("Raichur", "ರಾಯಚೂರು", 16.2120, 77.3439, ["Raichur", "Manvi", "Sindhanur", "Lingasugur"]),
    ("Ramanagara", "ರಾಮನಗರ", 12.7150, 77.2810, ["Ramanagara", "Channapatna", "Kanakapura", "Magadi"]),
    ("Shivamogga", "ಶಿವಮೊಗ್ಗ", 13.9299, 75.5681, ["Shivamogga", "Bhadravati", "Sagara", "Shikaripura"]),
    ("Udupi", "ಉಡುಪಿ", 13.3409, 74.7421, ["Udupi", "Kundapura", "Karkala", "Byndoor"]),
    ("Uttara Kannada", "ಉತ್ತರ ಕನ್ನಡ", 14.8182, 74.1416, ["Karwar", "Sirsi", "Kumta", "Bhatkal"]),
    ("Vijayanagara", "ವಿಜಯನಗರ", 15.2695, 76.3909, ["Hosapete", "Kudligi", "Hagaribommanahalli", "Harapanahalli"]),
    ("Vijayapura", "ವಿಜಯಪುರ", 16.8302, 75.7100, ["Vijayapura", "Indi", "Sindagi", "Basavana Bagewadi"]),
    ("Yadgir", "ಯಾದಗಿರಿ", 16.7700, 77.1400, ["Yadgir", "Shahapur", "Shorapur", "Gurmitkal"]),
    ("Mysuru", "ಮೈಸೂರು", 12.2958, 76.6394, ["Mysuru", "Nanjangud", "Hunsur", "T. Narasipura", "K. R. Nagar"]),
]

# name, kannada, duration(sow->harvest days), yield q/acre, spoilage %/day, seasonal peak week, amplitude, base price Rs/q
CROPS = [
    ("Tomato", "ಟೊಮೆಟೊ", 90, 100, 2.0, 27, 0.45, 1800),
    ("Ragi", "ರಾಗಿ", 120, 8, 0.02, 8, 0.12, 3600),
    ("Onion", "ಈರುಳ್ಳಿ", 120, 60, 0.15, 40, 0.35, 1900),
    ("Potato", "ಆಲೂಗಡ್ಡೆ", 100, 50, 0.20, 12, 0.22, 2200),
    ("Maize", "ಮೆಕ್ಕೆಜೋಳ", 110, 22, 0.05, 20, 0.14, 2100),
    ("Paddy", "ಭತ್ತ", 120, 20, 0.03, 32, 0.18, 2300),
    ("Sugarcane", "ಕಬ್ಬು", 330, 350, 0.01, 18, 0.12, 310),
    ("Cotton", "ಹತ್ತಿ", 160, 8, 0.03, 38, 0.20, 6500),
    ("Groundnut", "ಕಡಲೆಕಾಯಿ", 110, 7, 0.03, 28, 0.16, 5500),
    ("Tur (Pigeon Pea)", "ತೊಗರಿ", 160, 4, 0.02, 48, 0.18, 7000),
    ("Chilli", "ಮೆಣಸಿನಕಾಯಿ", 150, 18, 0.12, 10, 0.25, 9000),
    ("Cabbage", "ಎಲೆಕೋಸು", 90, 80, 0.20, 5, 0.20, 1600),
    ("Cauliflower", "ಹೂಕೋಸು", 100, 70, 0.20, 5, 0.20, 1800),
    ("Beans", "ಹುರುಳಿಕಾಯಿ", 75, 35, 0.25, 8, 0.20, 3000),
    ("Cucumber", "ಸೌತೆಕಾಯಿ", 65, 60, 0.30, 20, 0.20, 1800),
    ("Brinjal", "ಬದನೆಕಾಯಿ", 110, 80, 0.25, 24, 0.22, 2200),
    ("Okra", "ಬೆಂಡೆಕಾಯಿ", 60, 40, 0.30, 22, 0.20, 2500),
    ("Carrot", "ಕ್ಯಾರೆಟ್", 100, 70, 0.15, 4, 0.18, 2500),
    ("Chickpea", "ಕಡಲೆ", 110, 5, 0.02, 8, 0.15, 5500),
    ("Sunflower", "ಸೂರ್ಯಕಾಂತಿ", 95, 5, 0.03, 12, 0.14, 6000),
    ("Sorghum", "ಜೋಳ", 110, 10, 0.02, 25, 0.15, 3200),
    ("Bajra", "ಸಜ್ಜೆ", 85, 7, 0.02, 30, 0.15, 2600),
    ("Green Gram", "ಹೆಸರುಕಾಳು", 65, 4, 0.02, 30, 0.15, 7500),
    ("Black Gram", "ಉದ್ದಿನಕಾಳು", 85, 4, 0.02, 35, 0.15, 6800),
]

# (crop, day_from, english, kannada)  -- sample package of practices; verify with your KVK
TASKS = {
    "Tomato": [
        (0, "Prepare land, add farmyard manure, make raised beds", "ಭೂಮಿ ಸಿದ್ಧಪಡಿಸಿ, ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಹಾಕಿ, ಎತ್ತರದ ಮಡಿ ಮಾಡಿ"),
        (25, "Transplant healthy seedlings, irrigate lightly", "ಆರೋಗ್ಯಕರ ಸಸಿಗಳನ್ನು ನಾಟಿ ಮಾಡಿ, ಹಗುರ ನೀರಾವರಿ ಮಾಡಿ"),
        (40, "First weeding and top dressing; stake the plants", "ಮೊದಲ ಕಳೆ ತೆಗೆಯುವಿಕೆ, ಮೇಲುಗೊಬ್ಬರ; ಗಿಡಗಳಿಗೆ ಕೋಲು ಕಟ್ಟಿ"),
        (55, "Scout for leaf curl and blight; ask KVK before any spray", "ಎಲೆ ಸುರುಳಿ/ಅಂಗಮಾರಿ ಪರೀಕ್ಷಿಸಿ; ಸಿಂಪಡಣೆಗೆ ಮೊದಲು ಕೆವಿಕೆ ಸಲಹೆ ಪಡೆಯಿರಿ"),
        (75, "Check market price and plan picking schedule", "ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ನೋಡಿ, ಕೊಯ್ಲು ಯೋಜನೆ ಮಾಡಿ"),
        (90, "Begin harvest; use clean crates, avoid midday heat", "ಕೊಯ್ಲು ಆರಂಭಿಸಿ; ಸ್ವಚ್ಛ ಕ್ರೇಟ್ ಬಳಸಿ, ಮಧ್ಯಾಹ್ನದ ಬಿಸಿಲು ತಪ್ಪಿಸಿ"),
    ],
    "Ragi": [
        (0, "Prepare field and sow / raise nursery", "ಹೊಲ ಸಿದ್ಧಪಡಿಸಿ ಬಿತ್ತನೆ / ಸಸಿಮಡಿ ಮಾಡಿ"),
        (25, "Transplant or thin seedlings; first weeding", "ನಾಟಿ ಅಥವಾ ಸಸಿ ವಿರಳ ಮಾಡಿ; ಮೊದಲ ಕಳೆ ತೆಗೆಯಿರಿ"),
        (45, "Top dressing with nitrogen; second weeding", "ಸಾರಜನಕ ಮೇಲುಗೊಬ್ಬರ; ಎರಡನೇ ಕಳೆ ತೆಗೆಯಿರಿ"),
        (80, "Watch for blast disease; ask KVK before any spray", "ಬೆಂಕಿ ರೋಗ ಗಮನಿಸಿ; ಸಿಂಪಡಣೆಗೆ ಮೊದಲು ಕೆವಿಕೆ ಸಲಹೆ ಪಡೆಯಿರಿ"),
        (110, "Plan harvest labour and drying yard", "ಕೊಯ್ಲು ಕೆಲಸಗಾರರು ಮತ್ತು ಒಣಗಿಸುವ ಅಂಗಳ ಸಿದ್ಧಪಡಿಸಿ"),
        (120, "Harvest when ear heads turn brown; dry before storage", "ತೆನೆ ಕಂದು ಬಣ್ಣಕ್ಕೆ ತಿರುಗಿದಾಗ ಕೊಯ್ಲು; ಸಂಗ್ರಹಕ್ಕೂ ಮೊದಲು ಒಣಗಿಸಿ"),
    ],
    "Onion": [
        (0, "Prepare beds and sow nursery", "ಮಡಿ ಸಿದ್ಧಪಡಿಸಿ, ಸಸಿಮಡಿ ಬಿತ್ತನೆ ಮಾಡಿ"),
        (45, "Transplant seedlings", "ಸಸಿಗಳನ್ನು ನಾಟಿ ಮಾಡಿ"),
        (65, "Weeding and top dressing", "ಕಳೆ ತೆಗೆಯಿರಿ, ಮೇಲುಗೊಬ್ಬರ ಹಾಕಿ"),
        (95, "Reduce irrigation as bulbs mature", "ಗಡ್ಡೆ ಬಲಿತಂತೆ ನೀರಾವರಿ ಕಡಿಮೆ ಮಾಡಿ"),
        (120, "Harvest when tops fall; cure in shade before storage", "ಎಲೆ ಬಿದ್ದಾಗ ಕೊಯ್ಲು; ಸಂಗ್ರಹಕ್ಕೂ ಮೊದಲು ನೆರಳಿನಲ್ಲಿ ಒಣಗಿಸಿ"),
    ],
    "Potato": [
        (0, "Prepare ridges and plant certified seed tubers", "ಸಾಲು ಮಾಡಿ ಪ್ರಮಾಣೀಕೃತ ಬೀಜ ಗಡ್ಡೆ ನೆಡಿ"),
        (30, "Weeding and earthing up", "ಕಳೆ ತೆಗೆದು ಮಣ್ಣು ಏರಿಸಿ"),
        (55, "Watch for late blight; ask KVK before any spray", "ಅಂಗಮಾರಿ ಗಮನಿಸಿ; ಸಿಂಪಡಣೆಗೆ ಮೊದಲು ಕೆವಿಕೆ ಸಲಹೆ ಪಡೆಯಿರಿ"),
        (85, "Stop irrigation; allow skin to set", "ನೀರಾವರಿ ನಿಲ್ಲಿಸಿ; ಸಿಪ್ಪೆ ಗಟ್ಟಿಯಾಗಲು ಬಿಡಿ"),
        (100, "Harvest and grade tubers", "ಕೊಯ್ಲು ಮಾಡಿ, ಗಡ್ಡೆಗಳನ್ನು ವಿಂಗಡಿಸಿ"),
    ],
    "Maize": [
        (0, "Prepare field and sow with recommended spacing", "ಹೊಲ ಸಿದ್ಧಪಡಿಸಿ, ಶಿಫಾರಸು ಅಂತರದಲ್ಲಿ ಬಿತ್ತನೆ ಮಾಡಿ"),
        (20, "First weeding and thinning", "ಮೊದಲ ಕಳೆ ತೆಗೆಯುವಿಕೆ ಮತ್ತು ವಿರಳಗೊಳಿಸುವಿಕೆ"),
        (35, "Top dressing with nitrogen", "ಸಾರಜನಕ ಮೇಲುಗೊಬ್ಬರ ಹಾಕಿ"),
        (60, "Scout for fall armyworm; ask KVK before any spray", "ಸೈನಿಕ ಹುಳು ಪರೀಕ್ಷಿಸಿ; ಸಿಂಪಡಣೆಗೆ ಮೊದಲು ಕೆವಿಕೆ ಸಲಹೆ ಪಡೆಯಿರಿ"),
        (110, "Harvest when husks dry; dry grain to safe moisture", "ಹೊಟ್ಟು ಒಣಗಿದಾಗ ಕೊಯ್ಲು; ಧಾನ್ಯ ಸುರಕ್ಷಿತ ತೇವಾಂಶಕ್ಕೆ ಒಣಗಿಸಿ"),
    ],
}

# demo price series: (crop, district, [mandis with price multiplier])
SERIES = [
    ("Tomato", "Kolar", [("Kolar APMC", 1.00), ("Bengaluru Yeshwanthpur", 1.12)]),
    ("Ragi", "Hassan", [("Hassan APMC", 1.00), ("Mysuru APMC", 1.05)]),
    ("Onion", "Belagavi", [("Belagavi APMC", 1.00), ("Hubballi APMC", 1.06)]),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  phone TEXT, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user',
  district TEXT, taluk TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS districts(name TEXT PRIMARY KEY, name_kn TEXT, lat REAL, lng REAL, taluks TEXT);
CREATE TABLE IF NOT EXISTS crops(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, name_kn TEXT, duration_days INTEGER,
  yield_q_per_acre REAL, spoilage_pct_per_day REAL);
CREATE TABLE IF NOT EXISTS crop_tasks(
  id INTEGER PRIMARY KEY AUTOINCREMENT, crop TEXT, day_from INTEGER, title TEXT, title_kn TEXT);
CREATE TABLE IF NOT EXISTS prices(
  id INTEGER PRIMARY KEY AUTOINCREMENT, crop TEXT, district TEXT, mandi TEXT,
  date TEXT, modal_price REAL, arrivals REAL);
CREATE INDEX IF NOT EXISTS idx_prices ON prices(crop, district, date);
CREATE TABLE IF NOT EXISTS intentions(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, crop TEXT, district TEXT, taluk TEXT,
  month TEXT, simulated INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS plans(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, crop TEXT, district TEXT,
  sow_date TEXT, acres REAL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def seed_prices(con):
    rnd = random.Random(42)
    meta = {c[0]: c for c in CROPS}
    today = datetime.date.today()
    last_year = today.year - 1
    for crop, district, mandis in SERIES:
        _, _, _, _, _, peak, amp, base = meta[crop]
        year_shock = {y: rnd.uniform(-0.12, 0.12) for y in range(last_year - 4, last_year + 1)}
        for year in range(last_year - 4, last_year + 1):
            d = datetime.date(year, 1, 4)
            d -= datetime.timedelta(days=d.weekday())  # monday of week 1
            while d.year <= year and d <= datetime.date(year, 12, 28):
                week = min(d.isocalendar()[1], 52)
                season = math.cos(2 * math.pi * (week - peak) / 52)
                for mandi, mult in mandis:
                    price = base * mult * (1 + amp * season + year_shock[year] + rnd.uniform(-0.05, 0.05))
                    arrivals = 400 * (1 - 0.45 * season) * (1 + rnd.uniform(-0.1, 0.1))
                    con.execute("INSERT INTO prices(crop,district,mandi,date,modal_price,arrivals) VALUES(?,?,?,?,?,?)",
                                (crop, district, mandi, d.isoformat(), round(price, 1), round(max(arrivals, 20), 1)))
                d += datetime.timedelta(days=7)


def seed_intentions(con):
    rnd = random.Random(7)
    today = datetime.date.today()
    months = [(today.replace(day=1) + datetime.timedelta(days=31 * i)).strftime("%Y-%m") for i in range(0, 4)]
    plan = {"Kolar": {"Tomato": 62, "Ragi": 18, "Potato": 12, "Maize": 8},
            "Hassan": {"Ragi": 55, "Maize": 25, "Potato": 12, "Tomato": 8},
            "Belagavi": {"Onion": 58, "Maize": 22, "Potato": 12, "Tomato": 8}}
    for district, mix in plan.items():
        taluks = [d for d in DISTRICTS if d[0] == district][0][4]
        for month in months:
            for crop, weight in mix.items():
                for _ in range(weight):
                    con.execute("INSERT INTO intentions(user_id,crop,district,taluk,month,simulated) VALUES(NULL,?,?,?,?,1)",
                                (crop, district, rnd.choice(taluks), month))


def init():
    con = db()
    con.executescript(SCHEMA)
    # Idempotent catalog upgrade: add new districts/crops without deleting user data.
    for d in DISTRICTS:
        con.execute("INSERT OR IGNORE INTO districts VALUES(?,?,?,?,?)", (d[0], d[1], d[2], d[3], ",".join(d[4])))
    for c in CROPS:
        con.execute("INSERT OR IGNORE INTO crops(name,name_kn,duration_days,yield_q_per_acre,spoilage_pct_per_day) VALUES(?,?,?,?,?)", c[:5])
    for crop, items in TASKS.items():
        for day, en, kn in items:
            con.execute(
                "INSERT INTO crop_tasks(crop,day_from,title,title_kn) "
                "SELECT ?,?,?,? WHERE NOT EXISTS "
                "(SELECT 1 FROM crop_tasks WHERE crop=? AND day_from=?)",
                (crop, day, en, kn, crop, day)
            )
    if not con.execute("SELECT 1 FROM prices").fetchone():
        seed_prices(con)
    if not con.execute("SELECT 1 FROM intentions").fetchone():
        seed_intentions(con)
    if not con.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
        con.execute("INSERT INTO users(name,email,phone,password_hash,role) VALUES(?,?,?,?,'admin')",
                    ("Kisaan Admin", "admin@kisaanclock.com", "", hash_password("admin123")))
    if not con.execute("SELECT 1 FROM users WHERE role='user'").fetchone():
        con.execute("INSERT INTO users(name,email,phone,password_hash,role,district,taluk) VALUES(?,?,?,?,'user',?,?)",
                    ("Ramesh (demo farmer)", "farmer@kisaanclock.com", "9999999999", hash_password("farmer123"), "Kolar", "Kolar"))
    con.commit()
    con.close()
