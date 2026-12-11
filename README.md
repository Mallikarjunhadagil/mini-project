# Smart Farming Assistant

A web app that helps farmers with weather, expenses, mandi prices, plant disease detection and crop choice.

**Stack:** Flask + SQLite, scikit-learn (Random Forest), TensorFlow/Keras (MobileNetV2 CNN), Bootstrap 5, Chart.js.
**Data:** Open-Meteo or OpenWeatherMap (weather), Agmarknet via data.gov.in (prices), PlantVillage (disease training).

## What works out of the box, and what needs one more step

| Module | State after `python app.py` | To get the real thing |
|---|---|---|
| Dashboard, navigation, About | Works | - |
| Weather forecast | **Real data** from Open-Meteo, no key needed. GPS button, place search, 5-day forecast, alerts. | Optional: add `OPENWEATHER_API_KEY` to use OpenWeatherMap instead. |
| Farm expenses | **Works.** Sign up, add / edit / delete records, charts, saved in SQLite. | - |
| Crop market prices | Clearly labelled **SAMPLE DATA** | Add a free `DATA_GOV_API_KEY` (see below) for live Agmarknet prices. |
| Crop recommendation | **Works.** A Random Forest is trained and loaded. | It is trained on *synthetic* data (see "About the crop model"). Add the real CSV and retrain for best results. |
| Disease detection | **Demonstration mode.** It makes no diagnosis until a model exists. | Train the CNN once on PlantVillage (about 15 minutes with the quick settings below). |

Nothing is faked: whenever a module is in demo mode the page says so, and the **About Us** page lists every module's status.

## Language: English and ಕನ್ನಡ (Kannada)

Press **English | ಕನ್ನಡ** in the top bar. The choice is remembered in the browser. Menus, forms, tables, chart labels,
weather alerts, crop advice, dates and error messages switch language. Things that stay as they are, on purpose:

- **Disease symptoms, treatment and prevention text** stays in English (with a Kannada note on screen). A wrong
  translation of a chemical or dosage instruction could harm a crop, so have an agriculture officer review before translating it.
- Place names and crop names returned by live services (Open-Meteo, Agmarknet) that are not in the dictionary, and
  anything you type yourself (crop names and notes in your expense records).
- The Kannada wording was written by an AI and has **not been reviewed by a native speaker**. Please have a
  Kannada-speaking teacher or farmer check it. All text lives in `static/js/i18n_kn.js` (easy to edit);
  `static/js/i18n.js` is the switch itself. Untranslated text simply shows in English.

## 1. Run it (Windows PowerShell)

Use **Python 3.10, 3.11 or 3.12**. On a PC that also has a newer Python, ask for 3.11 explicitly, and make a fresh
virtual environment for this project (do not reuse the one from the gesture car).

```powershell
cd "C:\path\to\smart-farming-assistant"
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python app.py
```

Open **http://127.0.0.1:5000**. If PowerShell blocks the activate script, run
`Set-ExecutionPolicy -Scope Process RemoteSigned` first. On Mac or Linux use `python3 -m venv venv`,
`source venv/bin/activate` and `cp .env.example .env`.

The page libraries (Bootstrap, Chart.js, icons) load from a CDN, so the **first screen needs an internet connection**.
The database `farm.db` and a login-signing key are created automatically.

## 2. Settings (`.env`)

| Setting | Purpose |
|---|---|
| `OPENWEATHER_API_KEY` | Optional. Free key from openweathermap.org. New keys can take up to 2 hours to activate. |
| `DATA_GOV_API_KEY` | Free key for live prices: register at data.gov.in, then *My Account > API key*. |
| `DEMO_MODE=1` | Shows labelled SAMPLE weather and prices with no internet. Good for a demo with bad Wi-Fi. |
| `DISEASE_CONF_THRESHOLD` | Below this confidence (default 0.70) the app asks for another photo instead of guessing. |

Restart the app after editing `.env`.

## 3. Train the disease detection model (one time)

1. Download the PlantVillage images (for example the "PlantVillage Dataset" on Kaggle) and unzip them.
   You need the folder that **directly contains one folder per class**, e.g. `...\PlantVillage\color`
   (inside are folders like `Tomato___Late_blight`). For the "New Plant Diseases Dataset", use its `train` folder.
2. Install TensorFlow into the same virtual environment (Python 3.10 - 3.12 only; it is a large download):
   ```powershell
   pip install -r requirements-disease.txt
   ```
3. Train. This quick setting uses 300 images per class and takes roughly 15 minutes on a laptop CPU:
   ```powershell
   python ml\train_disease.py "C:\path\to\PlantVillage\color" --max-per-class 300 --epochs 4
   ```
   Leave out `--max-per-class` to use every image (better accuracy, several hours on a CPU).
4. Restart `python app.py`. The Disease Detection page now shows the model's accuracy on held-out photos.

The app only gives a diagnosis when the photo is sharp, bright and leaf-like **and** the model is confident.
Otherwise it asks for another photo. The model knows 14 crops (apple, blueberry, cherry, corn, grape, orange, peach,
bell pepper, potato, raspberry, soybean, squash, strawberry, tomato) and can be wrong on anything else.

## About the crop model

The well-known Kaggle "Crop Recommendation" dataset could not be downloaded while this project was built, so the
Random Forest was trained on **synthetic samples generated from typical growing ranges of 22 crops** (nitrogen,
phosphorus, potassium, pH, rainfall, temperature, humidity). It follows the same 7 inputs and 22 crops, but treat its
advice as a starting point. The page and the About page both say "synthetic data".

To use the real data: save the CSV as `data/Crop_recommendation.csv` (columns `N,P,K,temperature,humidity,ph,rainfall,label`)
and run `python ml\train_crop.py`. The app then reports the real dataset and its accuracy.

Notes on the inputs: *Rainfall* means average **monthly** rainfall in mm during the growing season. *Soil type* is not
a model input (the dataset has none); it only adds a note on whether the soil suits the recommended crop.
"Use my location" fills temperature and humidity from today's weather; rainfall is left for you to enter.

## About the market prices

Prices come from the "Current daily price of various commodities from various markets (Mandi)" dataset on data.gov.in.
Each update is stored in your database, and the price change is calculated against the previous market date that
was stored. On the first day there is nothing to compare with, so the change column shows "-" until the app has seen
a second market date (open the Market page again on another day).

## Tests

```powershell
python -m unittest discover -s tests -v
```

51 automated tests cover sign-up and login, expense records and totals, crop predictions, weather and market parsing,
alerts, disease-photo checks, and the training data preparation. Outside services are mocked, so no internet or keys are needed.

## Folder structure

```
smart-farming-assistant/
├── app.py                  Flask app: pages, login, JSON API
├── config.py               settings from .env
├── db.py                   SQLite schema (users, expenses, price_snapshots)
├── requirements.txt        everything except TensorFlow
├── requirements-disease.txt  TensorFlow (disease detection only)
├── .env.example            copy to .env
├── services/               weather.py  market.py  crop.py  disease.py
├── ml/                     train_crop.py  train_disease.py  disease_info.py (advice for 38 classes)
├── models/                 crop_model.joblib (included, retrains itself if unreadable)
├── data/                   optional Crop_recommendation.csv
├── templates/  static/     the pages, CSS and JavaScript (static/js/i18n*.js = English/Kannada switch)
└── tests/                  test_app.py
```

## Honest limits

- Disease and crop advice supports, but does not replace, a local agriculture officer or Krishi Vigyan Kendra (KVK).
- The disease CNN only knows the PlantVillage crops and was not built here: you train it on your own computer.
- Live market prices depend on data.gov.in being reachable and on your key; if a request fails the page falls back to
  labelled sample data and says why.
- Forecasts come from the weather service; the alert thresholds (for example 50 mm of rain, 40 °C) are general guidance, not local advisories.

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip install` fails on TensorFlow | Use Python 3.10 - 3.12, and install `requirements.txt` first, TensorFlow second. |
| Page looks unstyled | The CDN could not load. Check your internet connection. |
| Weather says it could not reach the service | Check your internet; or set `DEMO_MODE=1` for sample data. |
| "OpenWeatherMap rejected the API key" | New keys take up to 2 hours. Or empty the key to use Open-Meteo. |
| Location button does nothing | Allow location in the browser, or type your village or city. |
| Port 5000 is busy | Edit the last line of `app.py` and change the port number. |

---

## Farm Connect (farm-to-business marketplace)

Open **Farm Connect** in the sidebar (or `/farmconnect`). It lives inside this same app: same login, same database, same Flask app.

**What it does**
- Landing page, marketplace (search, location, category, price, quantity filters, sort by price / distance / newest), product pages with photo gallery.
- Farmers: list produce with photos, edit / pause / delete own listings, see purchase requests, accept / reject / counter-offer, send offers to buyers' requirements.
- Business buyers (restaurants, hotels, supermarkets, wholesalers, godowns): post purchase requirements, get matched farmers, send purchase requests, negotiate, confirm orders.
- Order workflow: request -> accept / counter -> buyer confirms -> order -> pickup or delivery arranged -> completed (or cancelled, stock returns to the listing).
- In-app chat with price proposals, unread counts and notifications; WhatsApp click-to-chat with a pre-filled message.
- Admin page (verify farmers/buyers, handle reported listings).

**Privacy and trust**
- Phone numbers are never public. The WhatsApp button appears only for signed-in users, only if the other person has a valid number AND ticked "let people contact me on WhatsApp".
- The "Verified" badge is set only by an administrator. There are no invented ratings or reviews.
- Photo uploads are checked, re-encoded as JPEG and renamed. Farm Connect does not handle payments.

**Setup**
1. `pip install -r requirements.txt` (nothing new is required). Optional instant chat: `pip install flask-socketio`. Without it chat still works and refreshes every ~3 seconds.
2. In `.env` set `ADMIN_EMAILS=you@example.com` (that account then sees an Admin link).
3. Photographs: no stock photos are bundled. Get a free key at https://www.pexels.com/api/, put `PEXELS_API_KEY=...` in `.env`, run `python tools/fetch_photos.py`. Credits are saved and shown at `/farmconnect/photo-credits`. Until then the pages show plain green tiles. You can also copy your own images into `static/farmconnect/photos/` and list them in `photos.json`.
4. Optional demo data: `python tools/seed_demo.py` (all rows marked demo, password `demo1234`); remove with `python tools/seed_demo.py --remove`. Never run it on a live site.
5. `python app.py`, then open http://127.0.0.1:5000/farmconnect

**Tests**: `python -m unittest discover -s tests` (84 tests: 51 original + 33 for Farm Connect).

**Known limits**: distances use approximate district centres; Kannada is translated only for the main Farm Connect labels (the rest stays English); the Socket.IO push path was not tested here (the polling path was).

## Hosting (always online)
See `DEPLOY_CLOUDRUN.md` for deploying to Google Cloud Run. The app reads `DATABASE_PATH`, `UPLOAD_PATH`, `SECRET_KEY`, `ADMIN_EMAILS`, `DATA_GOV_API_KEY` and `SEED_DEMO` from the environment.

## Role-based home page
`/` is the Farm Assistant home page with two cards. **Farmer** (`/farmer`) -> existing dashboard at `/home`;
**Business Buyer** (`/buyer`) -> Farm Connect buyer dashboard. Same `users` table and session as before (`users.role`).
Buyers are redirected away from farmer-only pages (home dashboard, expenses, disease, crop); farmers get "no access" on buyer pages.
Add the two card photos with `python tools/fetch_photos.py` (slots `farmer_card`, `supermarket_card`); until then green placeholders show.
Hosting online: see `DEPLOY_RENDER.md`.

## Farmer tools and order tracking
* `/farm/yield` Yield & revenue estimator (typical yields adjusted for irrigation, fertiliser, soil and optional soil/weather readings; an estimate, not a trained yield model).
* `/farm/calendar` crop calendar, `/farm/profit` profit report (expenses vs delivered Farm Connect sales), `/farm/alerts` mandi price alerts (live prices only).
* Orders: confirmed -> arranged -> packed -> out for delivery / ready for pickup -> completed. Stock is reserved when the order is confirmed;
  on delivery the farmer enters the quantity delivered: it is added to the product's "sold" total and any shortfall goes back into stock.
* Buyers can rate a farmer once per completed order; the average shows on the farmer's profile.

## Crop Recommendation - two parts
1. **I know my soil NPK values** - the original Random Forest recommendation (unchanged).
2. **I don't know NPK - use my location** - finds your district (GPS or typed place), shows your spot on Google Maps, lists rivers/canals/dams
   within ~5 km (OpenStreetMap), asks about well / borewell / canal water, then gives first priority to the crops most grown in your district
   (built-in Karnataka table in `data/karnataka_districts.py`) and then other crops that suit your soil, water and the current sowing season.
   To use real statistics instead, add `data/district_crops.csv` with columns `State,District,Crop,Area`.

## Farm Money and Dairy
* **Farm Money** (sidebar) has three tabs: *Invested (expenses)*, *Profit* and *Dairy (milk)*. The Profit tab combines crop costs, Farm Connect sales, sales recorded outside the app (local market, mandi, neighbour...) and milk income, with a period filter.
* **Dairy** (`/farm/dairy`): daily milk entries (litres, fat %, rate; or set the dairy's rate per fat point), daily price list, monthly totals, chart, dairy costs, CSV download.
* **Milk estimator** (`/farm/yield/milk`): animals x litres x milking days x price (fixed or by fat) minus feed and other costs.

## Production record and dairy management
Farm Money has a **Production** tab (harvest log, per-acre yield, sold / kept at home / in stock, milk totals) and Dairy has sub-tabs
**Milk record | Animals | Dairy payments | Fodder planner**. Animals carry vaccination / insemination / calving events with
due-date reminders (shown on the Dairy page and sent by the scheduled alert job), per-animal milk, a drop-in-milk warning,
and cattle buy/sell records that flow into the Profit tab. Fodder quantities and the typical yields shown are general guidelines, not veterinary or statistical data.
