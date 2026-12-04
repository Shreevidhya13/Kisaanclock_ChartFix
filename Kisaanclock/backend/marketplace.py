"""MongoDB-backed crop intelligence and farmer-to-admin produce marketplace."""
import os, datetime
from functools import lru_cache

try:
    from pymongo import MongoClient, DESCENDING
    from bson import ObjectId
except Exception:
    MongoClient = None
    ObjectId = None
    DESCENDING = -1

SAMPLE_CROPS = [
 {"name":"Tomato","soil":["loamy","sandy loam"],"seasons":["kharif","rabi"],"water_mm":650,"duration_days":90,"yield_q_acre":100,"seed_rate":"Nursery-raised seedlings; follow local KVK spacing","notes":"Avoid waterlogging; provide support and regular monitoring.","prices":[{"market":"Mangaluru APMC","district":"Dakshina Kannada","price":2400},{"market":"Puttur Market","district":"Dakshina Kannada","price":2250},{"market":"Bengaluru Yeshwanthpur","district":"Bengaluru Urban","price":2850}]},
 {"name":"Arecanut (intercrop: banana)","soil":["laterite","loamy"],"seasons":["kharif","rabi"],"water_mm":1200,"duration_days":365,"yield_q_acre":0,"seed_rate":"Long-term plantation; use only suitable established garden conditions","notes":"Long-term crop; not a short-cycle alternative. Confirm suitability with KVK.","prices":[{"market":"Mangaluru APMC","district":"Dakshina Kannada","price":42000},{"market":"Puttur Market","district":"Dakshina Kannada","price":40500}]},
 {"name":"Maize","soil":["loamy","red soil","sandy loam"],"seasons":["kharif","rabi"],"water_mm":500,"duration_days":110,"yield_q_acre":22,"seed_rate":"Use certified seed and locally recommended spacing","notes":"Needs moisture at flowering and grain filling; avoid standing water.","prices":[{"market":"Mangaluru APMC","district":"Dakshina Kannada","price":2200},{"market":"Hassan APMC","district":"Hassan","price":2300}]},
 {"name":"Ragi","soil":["red soil","loamy","laterite"],"seasons":["kharif","rabi"],"water_mm":450,"duration_days":120,"yield_q_acre":8,"seed_rate":"Direct sowing or nursery transplant as locally advised","notes":"Relatively drought tolerant after establishment; early weeding is important.","prices":[{"market":"Hassan APMC","district":"Hassan","price":3800},{"market":"Mysuru APMC","district":"Mysuru","price":3900}]},
 {"name":"Cowpea","soil":["sandy loam","red soil","loamy"],"seasons":["kharif","summer"],"water_mm":350,"duration_days":75,"yield_q_acre":5,"seed_rate":"Use locally recommended variety and spacing","notes":"Short-duration pulse; avoid waterlogging.","prices":[{"market":"Mangaluru APMC","district":"Dakshina Kannada","price":6800},{"market":"Puttur Market","district":"Dakshina Kannada","price":6600}]},
 {"name":"Green gram","soil":["sandy loam","red soil","loamy"],"seasons":["kharif","summer"],"water_mm":300,"duration_days":70,"yield_q_acre":4,"seed_rate":"Use certified seed and local package of practices","notes":"Short duration; sensitive to excess rain during flowering and pod maturity.","prices":[{"market":"Mangaluru APMC","district":"Dakshina Kannada","price":7200},{"market":"Mysuru APMC","district":"Mysuru","price":7000}]}
]

@lru_cache(maxsize=1)
def get_db():
    if MongoClient is None:
        raise RuntimeError("MongoDB driver missing. Run: pip install -r requirements.txt")
    uri=os.environ.get("MONGODB_URI")
    if not uri:
        raise RuntimeError("Set MONGODB_URI in backend/.env (see .env.example) to connect MongoDB Atlas or local MongoDB.")
    client=MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    return client[os.environ.get("MONGODB_DATABASE","kisaanclock")]

def seed():
    db=get_db()
    if db.crop_catalog.count_documents({}) == 0:
        db.crop_catalog.insert_many(SAMPLE_CROPS)
    if db.market_listings.count_documents({}) == 0:
        db.market_listings.insert_many([
          {"farmer_id":0,"farmer_name":"Demo Farmer - Ramesh","district":"Dakshina Kannada","taluk":"Puttur","crop":"Tomato","quantity_q":35,"asking_price":2600,"quality":"Grade A","harvest_date":datetime.date.today().isoformat(),"notes":"Firm, sorted tomatoes; sample listing","status":"pending","created_at":datetime.datetime.utcnow(),"demo":True},
          {"farmer_id":0,"farmer_name":"Demo Farmer - Lakshmi","district":"Hassan","taluk":"Hassan","crop":"Ragi","quantity_q":18,"asking_price":3700,"quality":"Clean, dried grain","harvest_date":datetime.date.today().isoformat(),"notes":"Moisture checked sample listing","status":"pending","created_at":datetime.datetime.utcnow(),"demo":True}
        ])
    db.market_listings.create_index([("status",1),("created_at",-1)])
    db.notifications.create_index([("user_id",1),("created_at",-1)])

def clean(doc):
    if not doc:return None
    doc["id"]=str(doc.pop("_id"))
    for key,value in list(doc.items()):
        if isinstance(value,datetime.datetime):
            doc[key]=value.isoformat()
    return doc

def recommend(soil, water, season, district):
    db=get_db(); items=list(db.crop_catalog.find({}))
    out=[]
    for c in items:
        soil_ok=soil in c["soil"] or soil=="any"
        water_ok=float(c["water_mm"])<=float(water)
        season_ok=season in c["seasons"] or season=="any"
        score=(45 if soil_ok else 0)+(35 if water_ok else 0)+(20 if season_ok else 0)
        if score:
            markets=c.get("prices",[])
            best=max(markets,key=lambda x:x["price"]) if markets else None
            out.append({"name":c["name"],"score":score,"duration_days":c["duration_days"],"water_mm":c["water_mm"],"yield_q_acre":c["yield_q_acre"],"soil_match":soil_ok,"water_match":water_ok,"season_match":season_ok,"notes":c["notes"],"seed_rate":c["seed_rate"],"markets":markets,"best_market":best,"estimated_gross_per_acre":round((c["yield_q_acre"] or 0)*(best["price"] if best else 0))})
    return sorted(out,key=lambda x:x["score"],reverse=True)


# Demonstration store catalog. Replace supplier details and indicative prices with verified vendors.
SHOP_ITEMS = [
 {"id":"seed-ragi","name":"Ragi certified seeds","category":"Seeds","description":"Certified ragi seed packet for sowing; choose a locally recommended variety.","unit":"1 kg packet","indicative_price":95,"seller":"Demo farm supply"},
 {"id":"seed-tomato","name":"Tomato seeds","category":"Seeds","description":"Vegetable seed packet for nursery raising. Check variety and season suitability.","unit":"10 g packet","indicative_price":180,"seller":"Demo farm supply"},
 {"id":"seed-cowpea","name":"Cowpea seeds","category":"Seeds","description":"Cowpea seed packet for short-duration pulse cultivation.","unit":"1 kg packet","indicative_price":140,"seller":"Demo farm supply"},
 {"id":"sapling-mango","name":"Mango graft sapling","category":"Saplings","description":"Grafted mango sapling; confirm cultivar and local suitability before purchase.","unit":"Per sapling","indicative_price":160,"seller":"Demo nursery"},
 {"id":"sapling-coconut","name":"Coconut sapling","category":"Saplings","description":"Nursery coconut planting material; verify variety and planting conditions.","unit":"Per sapling","indicative_price":120,"seller":"Demo nursery"},
 {"id":"sapling-banana","name":"Banana tissue-culture plant","category":"Saplings","description":"Tissue-culture banana plant for suitable local growing conditions.","unit":"Per plant","indicative_price":35,"seller":"Demo nursery"},
 {"id":"fert-compost","name":"Organic compost","category":"Fertilizers","description":"Composted organic soil amendment. Follow soil-test and local agricultural guidance.","unit":"25 kg bag","indicative_price":250,"seller":"Demo farm supply"},
 {"id":"tool-sprayer","name":"Manual garden sprayer","category":"Equipment","description":"General-purpose manual sprayer. Follow product safety instructions.","unit":"Per unit","indicative_price":650,"seller":"Demo equipment store"},
 {"id":"tool-hoe","name":"Farm hand hoe","category":"Equipment","description":"Basic hand tool for light weeding and soil work.","unit":"Per unit","indicative_price":320,"seller":"Demo equipment store"},
 {"id":"irrigation-drip","name":"Drip irrigation starter kit","category":"Irrigation","description":"Small plot drip irrigation starter kit; confirm pipe length and fittings.","unit":"Per kit","indicative_price":1800,"seller":"Demo equipment store"},
 {"id":"pump-water","name":"Portable water pump","category":"Equipment","description":"Small farm water pump listing. Check power, head and flow specifications with seller.","unit":"Per unit","indicative_price":4200,"seller":"Demo equipment store"}
]
