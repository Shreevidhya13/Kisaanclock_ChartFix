"""MongoDB marketplace and crop recommendation endpoints."""
import datetime
from core import route, ApiError
import marketplace as M

def store():
    try:return M.get_db()
    except Exception as e: raise ApiError(503,str(e))

@route("GET","/api/user/crop-advice","user")
def crop_advice(req):
    soil=req.q("soil","any"); water=req.q("water_mm","500"); season=req.q("season","any"); district=req.q("district",req.user.get("district") or "Dakshina Kannada")
    try: recs=M.recommend(soil,float(water),season,district)
    except Exception as e: raise ApiError(503,str(e))
    return {"recommendations":recs,"disclaimer":"Planning estimates based on bundled demonstration data, not a guarantee. Check current weather, soil test and KVK package of practices before sowing."}

@route("GET","/api/user/market-listings","user")
def my_listings(req):
    db=store(); docs=list(db.market_listings.find({"farmer_id":req.user["id"]}).sort("created_at",-1).limit(100))
    return {"listings":[M.clean(x) for x in docs]}

@route("POST","/api/user/market-listings","user")
def create_listing(req):
    b=req.json
    for k in ("crop","quantity_q","asking_price","quality","harvest_date"): 
        if b.get(k) in (None,""): raise ApiError(400,"'"+k+"' is required")
    try:q=float(b["quantity_q"]); p=float(b["asking_price"])
    except Exception: raise ApiError(400,"Quantity and price must be numbers")
    if q<=0 or p<=0: raise ApiError(400,"Quantity and price must be greater than zero")
    db=store(); doc={"farmer_id":req.user["id"],"farmer_name":req.user["name"],"district":req.user.get("district") or b.get("district",""),"taluk":req.user.get("taluk") or b.get("taluk",""),"crop":str(b["crop"]),"quantity_q":q,"asking_price":p,"quality":str(b["quality"]),"harvest_date":str(b["harvest_date"]),"notes":str(b.get("notes",""))[:1000],"status":"pending","created_at":datetime.datetime.utcnow(),"demo":False}
    result=db.market_listings.insert_one(doc)
    db.notifications.insert_one({"user_id":0,"role":"admin","listing_id":str(result.inserted_id),"message":f"New produce offer: {doc['crop']} from {doc['farmer_name']}","read":False,"created_at":datetime.datetime.utcnow()})
    return {"ok":True,"id":str(result.inserted_id)}

@route("GET","/api/user/market-notifications","user")
def user_notifications(req):
    db=store(); docs=list(db.notifications.find({"user_id":req.user["id"]}).sort("created_at",-1).limit(50))
    return {"notifications":[M.clean(x) for x in docs]}

@route("POST","/api/user/market-listings/<lid>/respond","user")
def respond_offer(req):
    b=req.json; action=b.get("action")
    if action not in ("accept","reject"): raise ApiError(400,"Choose accept or reject")
    db=store()
    try: oid=M.ObjectId(req.params["lid"])
    except Exception: raise ApiError(400,"Invalid listing id")
    listing=db.market_listings.find_one({"_id":oid,"farmer_id":req.user["id"]})
    if not listing: raise ApiError(404,"Offer not found")
    if listing.get("status")!="countered": raise ApiError(409,"There is no counter-offer to respond to")
    status="accepted" if action=="accept" else "farmer_rejected"
    db.market_listings.update_one({"_id":oid},{"$set":{"status":status,"farmer_response_at":datetime.datetime.utcnow()}})
    db.notifications.insert_one({"user_id":0,"role":"admin","listing_id":str(oid),"message":f"Farmer {action}ed the counter-offer for {listing['crop']}","read":False,"created_at":datetime.datetime.utcnow()})
    return {"ok":True,"status":status}

@route("GET","/api/admin/market-listings","admin")
def admin_listings(req):
    db=store(); docs=list(db.market_listings.find({}).sort("created_at",-1).limit(200))
    return {"listings":[M.clean(x) for x in docs]}

@route("GET","/api/admin/market-notifications","admin")
def admin_notifications(req):
    db=store(); docs=list(db.notifications.find({"role":"admin"}).sort("created_at",-1).limit(50))
    return {"notifications":[M.clean(x) for x in docs],"unread":db.notifications.count_documents({"role":"admin","read":False})}

@route("POST","/api/admin/market-listings/<lid>/decision","admin")
def decision(req):
    b=req.json; action=b.get("action"); db=store()
    if action not in ("accept","reject","counter"): raise ApiError(400,"Invalid decision")
    try:oid=M.ObjectId(req.params["lid"])
    except Exception: raise ApiError(400,"Invalid listing id")
    item=db.market_listings.find_one({"_id":oid})
    if not item: raise ApiError(404,"Listing not found")
    update={"reviewed_at":datetime.datetime.utcnow(),"reviewed_by":req.user["name"]}
    if action=="counter":
        try:p=float(b.get("counter_price"))
        except Exception: raise ApiError(400,"Enter a valid counter price")
        if p<=0: raise ApiError(400,"Counter price must be positive")
        update.update(status="countered",counter_price=p,admin_note=str(b.get("note",""))[:500])
        msg=f"Admin proposed ₹{p:,.0f}/quintal for your {item['crop']} offer. Please accept or reject."
    else:
        update["status"]="accepted" if action=="accept" else "rejected"
        update["admin_note"]=str(b.get("note",""))[:500]
        msg=f"Your {item['crop']} offer was {action}ed by admin."
    db.market_listings.update_one({"_id":oid},{"$set":update})
    db.notifications.insert_one({"user_id":item["farmer_id"],"role":"user","listing_id":str(oid),"message":msg,"read":False,"created_at":datetime.datetime.utcnow()})
    db.notifications.update_many({"role":"admin","listing_id":str(oid)},{"$set":{"read":True}})
    return {"ok":True,"status":update["status"]}

@route("POST","/api/admin/market-notifications/read","admin")
def mark_notifications(req):
    store().notifications.update_many({"role":"admin"},{"$set":{"read":True}})
    return {"ok":True}


# ---------- Farmer input shop ----------
@route("GET","/api/user/shop-items","user")
def shop_items(req):
    category=req.q("category","all").strip().lower()
    query=req.q("q","").strip().lower()
    items=M.SHOP_ITEMS
    if category not in ("","all"):
        items=[x for x in items if x["category"].lower()==category]
    if query:
        items=[x for x in items if query in (x["name"]+" "+x["description"]+" "+x["category"]).lower()]
    return {"items":items,"notice":"Demo catalog with indicative prices. Stock, seller identity, delivery and final prices must be confirmed before purchase."}

@route("POST","/api/user/shop-requests","user")
def create_shop_request(req):
    b=req.json
    for field in ("item_id","quantity"):
        if b.get(field) in (None,""): raise ApiError(400,"'"+field+"' is required")
    item=next((x for x in M.SHOP_ITEMS if x["id"]==str(b["item_id"])),None)
    if not item: raise ApiError(404,"Store item not found")
    try: quantity=float(b["quantity"])
    except Exception: raise ApiError(400,"Enter a valid quantity")
    if quantity<=0 or quantity>10000: raise ApiError(400,"Quantity must be between 0 and 10000")
    db=store()
    doc={"farmer_id":req.user["id"],"farmer_name":req.user["name"],"item_id":item["id"],"item_name":item["name"],
         "category":item["category"],"quantity":quantity,"unit":item["unit"],"message":str(b.get("message",""))[:500],
         "status":"request_sent","created_at":datetime.datetime.utcnow()}
    result=db.shop_requests.insert_one(doc)
    db.notifications.insert_one({"user_id":0,"role":"admin","shop_request_id":str(result.inserted_id),
        "message":f"Farm store request: {item['name']} × {quantity:g} from {req.user['name']}",
        "read":False,"created_at":datetime.datetime.utcnow()})
    return {"ok":True,"id":str(result.inserted_id),"message":"Request sent. The seller must confirm availability and final price."}

@route("GET","/api/user/shop-requests","user")
def my_shop_requests(req):
    db=store()
    docs=list(db.shop_requests.find({"farmer_id":req.user["id"]}).sort("created_at",-1).limit(100))
    return {"requests":[M.clean(x) for x in docs]}


@route("GET","/api/admin/shop-requests","admin")
def admin_shop_requests(req):
    db=store()
    docs=list(db.shop_requests.find({}).sort("created_at",-1).limit(300))
    return {"requests":[M.clean(x) for x in docs]}

@route("POST","/api/admin/shop-requests/<rid>/decision","admin")
def admin_shop_decision(req):
    b=req.json; status=b.get("status")
    if status not in ("contacted","unavailable","fulfilled"): raise ApiError(400,"Invalid request status")
    try: oid=M.ObjectId(req.params["rid"])
    except Exception: raise ApiError(400,"Invalid request id")
    db=store(); item=db.shop_requests.find_one({"_id":oid})
    if not item: raise ApiError(404,"Store request not found")
    db.shop_requests.update_one({"_id":oid},{"$set":{"status":status,"admin_note":str(b.get("note",""))[:500],"updated_at":datetime.datetime.utcnow()}})
    db.notifications.insert_one({"user_id":item["farmer_id"],"role":"user","message":f"Store request for {item['item_name']}: {status}. {str(b.get('note',''))[:300]}",
        "read":False,"created_at":datetime.datetime.utcnow()})
    return {"ok":True,"status":status}
