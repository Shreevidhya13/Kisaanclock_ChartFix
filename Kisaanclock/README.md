# Kisaanclock — crop planning and farmer market connection

This project contains a farmer portal, a separate admin portal, a legacy harvest-price planner, and a MongoDB-backed crop-advisor / produce-offer workflow.

## Run the project

1. Install Python 3.9+ and MongoDB Atlas (or local MongoDB).
2. Open `backend/.env.example`, copy it to `backend/.env`, and put your MongoDB connection string in `MONGODB_URI`. Set `MONGODB_DATABASE=kisaanclock`.
3. Optional: create a Gemini API key in Google AI Studio and add it as `GEMINI_API_KEY` in `backend/.env`. The chatbot uses this key; never enter a Gmail password or verification code. Without a key, the app uses its built-in safe fallback responses.
4. Install backend dependencies from the `backend` folder:
   ```bash
   python -m pip install -r requirements.txt
   ```
5. Start the app from the `backend` folder:
   ```bash
   python server.py
   ```
   Windows users can also run `start.bat` from the project root after completing steps 2–3.
6. Open `http://localhost:8000/user/` or `http://localhost:8000/admin/`.

## Demo accounts

- Farmer: `farmer@kisaanclock.com` / `farmer123`
- Admin: `admin@kisaanclock.com` / `admin123`

Change demo passwords before deploying publicly. Do not expose a development database or sample credentials on a public deployment.

## Implemented workflows

### Farmer portal
- Login / registration and profile district / taluk.
- Crop advisor: enter soil type, available seasonal water and season; receive ranked crop matches, estimated crop duration, indicative water requirement, sample yield, approximate gross value for the selected land size, and sample market locations/prices.
- Harvest-window planner, historical-price comparison, glut-risk indicator and sell-or-wait calculator.
- Live current weather plus today, tomorrow and 7-day forecast from Open-Meteo, and crop task calendar. Weather requires an internet connection; the forecast is not a seasonal climate prediction.
- Custom “Other” entries for district, taluk, crop, soil type and season. Custom locations need coordinates for location-specific weather.
- Farm Store catalog for seeds, saplings, fertilizers, equipment and irrigation supplies. Farmers can send item requests and view request status; admins can review and update those requests.
- Submit harvested crop details: crop, quantity, asking price, quality, harvest-ready date and notes.
- Track offer status and admin notifications. A farmer can accept or reject an admin counter-price.

### Admin portal
- Existing farmer, crop, price-history and sowing-intention dashboard.
- Produce-offer inbox and unread notification count.
- Farm Store request inbox with contacted / fulfilled / unavailable status updates.
- Accept, reject, or counter the farmer's asking price. The farmer sees the decision in their portal and decides on a counter-offer.

## Farm Store and chatbot configuration

- Farm Store catalog entries and indicative prices are demonstration data in `backend/marketplace.py`; verify real suppliers, stock, prices and delivery before using commercially.
- Store requests are saved in MongoDB (`shop_requests`) and surfaced in the admin portal. The request workflow does not collect payment or confirm an order.
- Add a Gemini API key as `GEMINI_API_KEY` in `backend/.env`. Keep `.env` private and never commit it. A Gmail password or one-time verification code is not an AI API key.

## Database design

- Existing login, historical mandi price planner, crop tasks and sowing plans continue using the included SQLite database (`backend/data/kisaanclock.db`) to preserve the original working project.
- The new crop catalog, market listing / negotiation workflow, and notifications are stored in **MongoDB** (`crop_catalog`, `market_listings`, `notifications` collections). MongoDB is initialized and seeded on server start when a connection is configured.
- If MongoDB is not configured, the original SQLite planner/login still starts, but the new MongoDB features show a clear configuration error. Configure MongoDB to use all new workflows.
- MongoDB collection sample data is also provided in `backend/data/sample_marketplace.json`. Mongo seed data is inserted only when the relevant collection is empty.

## Sample data and accuracy

The built-in crop parameters, yields, water needs, market prices, and example produce offers are **demo data** for demonstrating the workflow. They are not live quotes, guaranteed yields, or official agronomic recommendations. Market comparisons should be replaced with current Agmarknet / APMC data. Water requirements vary with soil, rainfall, crop variety, irrigation method and growth stage. Confirm sowing choices, varieties and crop practices with the local Krishi Vigyan Kendra (KVK) and a soil test.

The weather card uses Open-Meteo 7-day forecast data. It does not claim to forecast the weather at the future harvest date. A seasonal weather/climate service and verified district-specific agronomy data would be required for production-grade recommendations.

## Existing price data upload

Admin → Price data accepts CSV columns `crop,district,mandi,date,modal_price,arrivals` (`date` in `YYYY-MM-DD`, price in ₹/quintal). Demo historical series are generated for demonstration. Replace them with verified data before relying on the planner.

## Deployment notes

Use HTTPS, set a strong `KISAAN_SECRET`, secure the MongoDB URI, change demo credentials, configure database network access and backups, and replace demo market data before public use. This starter project does not implement payment processing, legal contracts, logistics booking, or a verified buyer identity system; an accepted offer records the negotiation status only.


## Final fixes in this build

- The registration and farmer dashboard district list includes all 31 Karnataka districts. The crop selector includes 24 crops, and all remain selectable even when local historical market-price data is not available.
- The harvest planner still calculates a duration-based harvest date for every district/crop choice. It does not invent a market price: combinations without uploaded price history clearly show that price and income estimates are unavailable.
- The microphone now records audio in the browser and sends WAV audio to the backend for Gemini transcription. Select English or Kannada in the dashboard before recording; press the microphone once to start and again to stop and submit. This avoids relying on Edge/Chrome's separate Web Speech network service.
- Voice transcription requires `GEMINI_API_KEY` and a model with audio input support. Set `GEMINI_AUDIO_MODEL=gemini-2.5-flash` in `backend/.env`. Microphone access must be allowed for `http://localhost:8000`.
- The assistant is instructed to answer fully in the selected language. The duplicated chatbot/microphone implementation and duplicate ask-route registration have been removed.
- Copy `backend/.env.example` to `backend/.env` and enter your own credentials. The deliverable intentionally does not contain `.env`, database files, or generated secret files.

**Data note:** The 31-district and 24-crop selectors do not mean verified mandi-price history exists for every combination. Upload real district/crop price records through the admin price-data workflow before using price comparisons. Date-only harvest windows are planning estimates based on the crop-duration values in the app.
