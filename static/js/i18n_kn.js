/* Kannada (ಕನ್ನಡ) text for Smart Farming Assistant.
   exact: whole-string translations.  CROPS/DIS/SOIL...: name tables used by patterns.
   Please have a Kannada-speaking farmer or teacher review the wording before public use. */
(function () {
  const CROPS = {
    rice: "ಭತ್ತ", maize: "ಮೆಕ್ಕೆಜೋಳ", chickpea: "ಕಡಲೆ", kidneybeans: "ರಾಜ್ಮಾ ಕಾಳು", pigeonpeas: "ತೊಗರಿ",
    mothbeans: "ಮೋತ್ ಬೀನ್", mungbean: "ಹೆಸರುಕಾಳು", blackgram: "ಉದ್ದು", lentil: "ಮಸೂರ್ ಬೇಳೆ",
    pomegranate: "ದಾಳಿಂಬೆ", banana: "ಬಾಳೆ", mango: "ಮಾವು", grapes: "ದ್ರಾಕ್ಷಿ", watermelon: "ಕಲ್ಲಂಗಡಿ",
    muskmelon: "ಖರ್ಬೂಜ", apple: "ಸೇಬು", orange: "ಕಿತ್ತಳೆ", papaya: "ಪಪ್ಪಾಯಿ", coconut: "ತೆಂಗು",
    cotton: "ಹತ್ತಿ", jute: "ಸೆಣಬು", coffee: "ಕಾಫಿ",
    tomato: "ಟೊಮೆಟೊ", onion: "ಈರುಳ್ಳಿ", potato: "ಆಲೂಗಡ್ಡೆ", wheat: "ಗೋಧಿ", "green chilli": "ಹಸಿರು ಮೆಣಸಿನಕಾಯಿ",
    groundnut: "ಕಡಲೆಕಾಯಿ", turmeric: "ಅರಿಶಿನ", "tur (arhar)": "ತೊಗರಿ (ತೂರ್/ಅರ್ಹರ್)",
    blueberry: "ಬ್ಲೂಬೆರಿ", cherry: "ಚೆರಿ", "cherry (including sour)": "ಚೆರಿ (ಹುಳಿ ಚೆರಿ ಸೇರಿ)", "corn (maize)": "ಮೆಕ್ಕೆಜೋಳ",
    grape: "ದ್ರಾಕ್ಷಿ", peach: "ಪೀಚ್", "pepper, bell": "ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ (ಕ್ಯಾಪ್ಸಿಕಂ)", raspberry: "ರಾಸ್ಬೆರಿ",
    soybean: "ಸೋಯಾಬೀನ್", squash: "ಸ್ಕ್ವಾಷ್", strawberry: "ಸ್ಟ್ರಾಬೆರಿ"
  };
  const DIS = {
    "apple scab": "ಸೇಬಿನ ಕಜ್ಜಿ ರೋಗ (ಆಪಲ್ ಸ್ಕ್ಯಾಬ್)", "bacterial spot": "ಬ್ಯಾಕ್ಟೀರಿಯಾ ಚುಕ್ಕೆ ರೋಗ", "black rot": "ಕಪ್ಪು ಕೊಳೆ ರೋಗ",
    "cedar apple rust": "ಸೀಡರ್ ಆಪಲ್ ತುಕ್ಕು ರೋಗ", "cercospora leaf spot gray leaf spot": "ಸರ್ಕೋಸ್ಪೋರಾ / ಬೂದು ಎಲೆ ಚುಕ್ಕೆ ರೋಗ",
    "common rust": "ಸಾಮಾನ್ಯ ತುಕ್ಕು ರೋಗ", "early blight": "ಆರಂಭಿಕ ಅಂಗಮಾರಿ ರೋಗ", "esca (black measles)": "ಎಸ್ಕಾ (ಬ್ಲ್ಯಾಕ್ ಮೀಸಲ್ಸ್)",
    "haunglongbing (citrus greening)": "ಹುವಾಂಗ್‌ಲಾಂಗ್‌ಬಿಂಗ್ (ಸಿಟ್ರಸ್ ಗ್ರೀನಿಂಗ್)", "late blight": "ತಡ ಅಂಗಮಾರಿ ರೋಗ",
    "leaf mold": "ಎಲೆ ಅಚ್ಚು ರೋಗ", "leaf blight (isariopsis leaf spot)": "ಎಲೆ ಅಂಗಮಾರಿ (ಇಸಾರಿಯೋಪ್ಸಿಸ್ ಎಲೆ ಚುಕ್ಕೆ)",
    "leaf scorch": "ಎಲೆ ಸುಡುವಿಕೆ", "northern leaf blight": "ಉತ್ತರ ಎಲೆ ಅಂಗಮಾರಿ ರೋಗ", "powdery mildew": "ಬೂದಿ ರೋಗ (ಪೌಡರಿ ಮಿಲ್ಡ್ಯೂ)",
    "septoria leaf spot": "ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ ರೋಗ", "spider mites two-spotted spider mite": "ಜೇಡ ನುಸಿ (ಎರಡು ಚುಕ್ಕೆಯ ಜೇಡ ನುಸಿ)",
    "target spot": "ಗುರಿ ಚುಕ್ಕೆ ರೋಗ", "tomato yellow leaf curl virus": "ಟೊಮೆಟೊ ಹಳದಿ ಎಲೆ ಸುರುಳಿ ವೈರಸ್",
    "tomato mosaic virus": "ಟೊಮೆಟೊ ಮೊಸಾಯಿಕ್ ವೈರಸ್", healthy: "ಆರೋಗ್ಯಕರ"
  };
  const SOILB = { Alluvial: "ಮೆಕ್ಕಲು", "Black (Regur)": "ಕಪ್ಪು (ರೆಗುರ್)", Red: "ಕೆಂಪು", Laterite: "ಜಂಬಿಟ್ಟಿಗೆ", Sandy: "ಮರಳು", Loamy: "ಗೋಡು (ಲೋಮ್)", Clay: "ಜೇಡಿ" };
  const LABEL = { "Nitrogen (N)": "ಸಾರಜನಕ (N)", "Phosphorus (P)": "ರಂಜಕ (P)", "Potassium (K)": "ಪೊಟ್ಯಾಶಿಯಂ (K)", Temperature: "ತಾಪಮಾನ", Humidity: "ಆರ್ದ್ರತೆ", "Soil pH": "ಮಣ್ಣಿನ pH", Rainfall: "ಮಳೆ" };
  const UNIT = { "kg/ha": "ಕೆ.ಜಿ/ಹೆಕ್ಟೇರ್", mm: "ಮಿ.ಮೀ", "°C": "°C", "%": "%", "km/h": "ಕಿ.ಮೀ/ಗಂ" };
  const CATS = { Cereals: "ಧಾನ್ಯಗಳು", Pulses: "ದ್ವಿದಳ ಧಾನ್ಯಗಳು", Vegetables: "ತರಕಾರಿಗಳು", Fruits: "ಹಣ್ಣುಗಳು", Oilseeds: "ಎಣ್ಣೆಕಾಳುಗಳು",
    Spices: "ಸಂಬಾರ ಪದಾರ್ಥಗಳು", "Fibre & Cash crops": "ನಾರು ಮತ್ತು ವಾಣಿಜ್ಯ ಬೆಳೆಗಳು", Others: "ಇತರೆ" };

  const ci = s => CROPS[String(s).toLowerCase()];
  const crop = s => ci(s) || s;
  const soil = s => SOILB[s] || s;
  const lab = s => LABEL[s] || s;
  const unit = u => (u == null ? "" : UNIT[u.trim()] || u.trim());
  const sp = u => (u ? " " + unit(u) : "");

  // "Tomato - Late blight" -> Kannada
  function diseaseLabel(s) {
    const i = s.indexOf(" - ");
    if (i < 0) return null;
    const c = ci(s.slice(0, i)), d = DIS[s.slice(i + 3).toLowerCase()];
    return c && d ? c + " - " + d : null;
  }

  const KN_PLACE = n => (exact[n] && /^[^\x00-\x7F]/.test(exact[n]) ? exact[n] : null);
  const exact = {
    "Farm Money": "ಕೃಷಿ ಹಣಕಾಸು", "Invested (expenses)": "ಹೂಡಿಕೆ (ವೆಚ್ಚ)", "Profit": "ಲಾಭ", "Dairy (milk)": "ಹೈನುಗಾರಿಕೆ (ಹಾಲು)", "Add milk": "ಹಾಲು ಸೇರಿಸಿ", "Save milk": "ಹಾಲು ಉಳಿಸಿ", "Litres": "ಲೀಟರ್", "Fat %": "ಕೊಬ್ಬು %", "Morning": "ಬೆಳಿಗ್ಗೆ", "Evening": "ಸಂಜೆ", "Save sale": "ಮಾರಾಟ ಉಳಿಸಿ", "Daily price list": "ದಿನದ ಬೆಲೆ ಪಟ್ಟಿ", "Monthly totals": "ಮಾಸಿಕ ಒಟ್ಟು", "Milk estimator": "ಹಾಲು ಅಂದಾಜು",
    /* farmer tools */
    "Yield Estimator": "ಇಳುವರಿ ಅಂದಾಜು", "Crop Calendar": "ಬೆಳೆ ಕ್ಯಾಲೆಂಡರ್", "Profit Report": "ಲಾಭ ವರದಿ", "Price Alerts": "ಬೆಲೆ ಎಚ್ಚರಿಕೆಗಳು",
    "Yield & Revenue Estimator": "ಇಳುವರಿ ಮತ್ತು ಆದಾಯ ಅಂದಾಜು", "Land area": "ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ", "Estimate": "ಅಂದಾಜು ಮಾಡಿ",
    "Expected": "ನಿರೀಕ್ಷಿತ", "Low": "ಕಡಿಮೆ", "Good season": "ಒಳ್ಳೆಯ ಸೀಸನ್", "Show schedule": "ವೇಳಾಪಟ್ಟಿ ತೋರಿಸಿ", "Save alert": "ಎಚ್ಚರಿಕೆ ಉಳಿಸಿ",
    "Total expenses": "ಒಟ್ಟು ಖರ್ಚು", "Profit": "ಲಾಭ", "Loss": "ನಷ್ಟ", "Mark packed": "ಪ್ಯಾಕ್ ಮಾಡಲಾಗಿದೆ", "Mark delivered": "ತಲುಪಿಸಲಾಗಿದೆ ಎಂದು ಗುರುತಿಸಿ",
    "Rate this farmer": "ಈ ರೈತರಿಗೆ ರೇಟಿಂಗ್ ನೀಡಿ", "Buyer reviews": "ಖರೀದಿದಾರರ ವಿಮರ್ಶೆಗಳು",
    /* role-based welcome + auth pages */
    "Empowering Farmers. Connecting Businesses. Growing Together.": "ರೈತರಿಗೆ ಶಕ್ತಿ. ವ್ಯಾಪಾರಗಳಿಗೆ ಸಂಪರ್ಕ. ಒಟ್ಟಿಗೆ ಬೆಳೆಯೋಣ.",
    "I'm a Farmer": "ನಾನು ರೈತ", "I'm a Business Buyer": "ನಾನು ವ್ಯಾಪಾರ ಖರೀದಿದಾರ",
    "Manage your crops, detect plant diseases, get farming assistance and connect with buyers.": "ನಿಮ್ಮ ಬೆಳೆಗಳನ್ನು ನಿರ್ವಹಿಸಿ, ಸಸ್ಯ ರೋಗಗಳನ್ನು ಪತ್ತೆಹಚ್ಚಿ, ಕೃಷಿ ಸಹಾಯ ಪಡೆಯಿರಿ ಮತ್ತು ಖರೀದಿದಾರರೊಂದಿಗೆ ಸಂಪರ್ಕ ಸಾಧಿಸಿ.",
    "Discover fresh agricultural produce and purchase directly from farmers.": "ತಾಜಾ ಕೃಷಿ ಉತ್ಪನ್ನಗಳನ್ನು ಹುಡುಕಿ ಮತ್ತು ರೈತರಿಂದ ನೇರವಾಗಿ ಖರೀದಿಸಿ.",
    "Farmer Login / Register": "ರೈತ ಲಾಗಿನ್ / ನೋಂದಣಿ", "Business Login / Register": "ವ್ಯಾಪಾರ ಲಾಗಿನ್ / ನೋಂದಣಿ",
    "Back to Home": "ಮುಖಪುಟಕ್ಕೆ ಹಿಂದಿರುಗಿ", "Farmer Login": "ರೈತ ಲಾಗಿನ್", "Business Login": "ವ್ಯಾಪಾರ ಲಾಗಿನ್",
    "Create account": "ಖಾತೆ ತೆರೆಯಿರಿ", "Create business account": "ವ್ಯಾಪಾರ ಖಾತೆ ತೆರೆಯಿರಿ",
    "Email": "ಇಮೇಲ್", "Password": "ಪಾಸ್‌ವರ್ಡ್", "Confirm password": "ಪಾಸ್‌ವರ್ಡ್ ದೃಢೀಕರಿಸಿ", "Phone": "ಫೋನ್",
    "Full name": "ಪೂರ್ಣ ಹೆಸರು", "Owner name": "ಮಾಲೀಕರ ಹೆಸರು", "Business name": "ವ್ಯಾಪಾರದ ಹೆಸರು", "Business type": "ವ್ಯಾಪಾರದ ಪ್ರಕಾರ",
    "Business location": "ವ್ಯಾಪಾರದ ಸ್ಥಳ", "Buyer Dashboard": "ಖರೀದಿದಾರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "My Requests": "ನನ್ನ ವಿನಂತಿಗಳು", "My Orders": "ನನ್ನ ಆರ್ಡರ್‌ಗಳು",
    "Supermarket": "ಸೂಪರ್‌ಮಾರ್ಕೆಟ್", "Restaurant": "ರೆಸ್ಟೋರೆಂಟ್", "Grocery Store": "ದಿನಸಿ ಅಂಗಡಿ", "Wholesaler": "ಸಗಟು ವ್ಯಾಪಾರಿ", "Other": "ಇತರೆ",
    "Farm Connect": "ಫಾರ್ಮ್ ಕನೆಕ್ಟ್", "Marketplace": "ಮಾರುಕಟ್ಟೆ", "Dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "Requests": "ವಿನಂತಿಗಳು", "Orders": "ಆರ್ಡರ್‌ಗಳು", "Messages": "ಸಂದೇಶಗಳು",
    "Explore Products": "ಉತ್ಪನ್ನಗಳನ್ನು ನೋಡಿ", "Join as a Farmer": "ರೈತರಾಗಿ ಸೇರಿ", "Register as a Business Buyer": "ವ್ಯಾಪಾರ ಖರೀದಿದಾರರಾಗಿ ನೋಂದಾಯಿಸಿ",
    "Farmers Registered": "ನೋಂದಾಯಿತ ರೈತರು", "Products Available": "ಲಭ್ಯವಿರುವ ಉತ್ಪನ್ನಗಳು", "Business Buyers": "ವ್ಯಾಪಾರ ಖರೀದಿದಾರರು", "Orders Completed": "ಪೂರ್ಣಗೊಂಡ ಆರ್ಡರ್‌ಗಳು",
    "From Our Farms to Your Business": "ನಮ್ಮ ಹೊಲಗಳಿಂದ ನಿಮ್ಮ ವ್ಯಾಪಾರಕ್ಕೆ", "Fresh Produce Directly From Farmers": "ರೈತರಿಂದ ನೇರವಾಗಿ ತಾಜಾ ಉತ್ಪನ್ನಗಳು",
    "View Details": "ವಿವರ ನೋಡಿ", "Contact Farmer": "ರೈತರನ್ನು ಸಂಪರ್ಕಿಸಿ", "Send Purchase Request": "ಖರೀದಿ ವಿನಂತಿ ಕಳುಹಿಸಿ", "Add New Product": "ಹೊಸ ಉತ್ಪನ್ನ ಸೇರಿಸಿ", "Find Farmers": "ರೈತರನ್ನು ಹುಡುಕಿ",

    // layout
    "Smart Farming Assistant": "ಸ್ಮಾರ್ಟ್ ಫಾರ್ಮಿಂಗ್ ಅಸಿಸ್ಟೆಂಟ್", "Smart Farming": "ಸ್ಮಾರ್ಟ್ ಫಾರ್ಮಿಂಗ್", ASSISTANT: "ಸಹಾಯಕ",
    "Home Dashboard": "ಮುಖಪುಟ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "Weather Forecast": "ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ", "Farm Expense Records": "ಕೃಷಿ ವೆಚ್ಚದ ದಾಖಲೆಗಳು",
    "Crop Market Prices": "ಬೆಳೆ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು", "Disease Detection": "ರೋಗ ಪತ್ತೆ", "Crop Recommendation": "ಬೆಳೆ ಶಿಫಾರಸು", "About Us": "ನಮ್ಮ ಬಗ್ಗೆ",
    "Weather forecast": "ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ", "Farm expense records": "ಕೃಷಿ ವೆಚ್ಚದ ದಾಖಲೆಗಳು", "Crop market prices": "ಬೆಳೆ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು",
    "Disease detection": "ರೋಗ ಪತ್ತೆ", "Crop recommendation": "ಬೆಳೆ ಶಿಫಾರಸು", "Market prices": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು", Weather: "ಹವಾಮಾನ",
    "Decisions backed by weather, prices and AI.": "ಹವಾಮಾನ, ಬೆಲೆ ಮತ್ತು AI ಆಧಾರಿತ ನಿರ್ಧಾರಗಳು.", "Open menu": "ಮೆನು ತೆರೆಯಿರಿ",
    "Log in": "ಲಾಗಿನ್", "Log out": "ಲಾಗ್ ಔಟ್", "Sign up": "ಸೈನ್ ಅಪ್", "Close": "ಮುಚ್ಚಿ", "Loading...": "ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
    "Checking...": "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...", "Welcome, Farmer": "ಸ್ವಾಗತ, ರೈತರೇ", Search: "ಹುಡುಕಿ", Refresh: "ರಿಫ್ರೆಶ್", Edit: "ತಿದ್ದಿ", Delete: "ಅಳಿಸಿ",
    Live: "ನೇರ", Demo: "ಡೆಮೊ", "Not set up": "ಸಿದ್ಧವಾಗಿಲ್ಲ", "Real data": "ನಿಜವಾದ ದತ್ತಾಂಶ", "Synthetic data": "ಕೃತಕ ದತ್ತಾಂಶ", "synthetic data": "ಕೃತಕ ದತ್ತಾಂಶ",
    "Demonstration mode:": "ಪ್ರಾತ್ಯಕ್ಷಿಕೆ ಸ್ಥಿತಿ:", "SAMPLE DATA - not live prices.": "ಮಾದರಿ ದತ್ತಾಂಶ - ಇವು ನೇರ ಬೆಲೆಗಳಲ್ಲ.",
    // home
    "Location not set": "ಸ್ಥಳ ಹೊಂದಿಸಿಲ್ಲ", "Use My Current Location": "ನನ್ನ ಈಗಿನ ಸ್ಥಳ ಬಳಸಿ", "Village, city or district": "ಗ್ರಾಮ, ನಗರ ಅಥವಾ ಜಿಲ್ಲೆ",
    "Today's weather": "ಇಂದಿನ ಹವಾಮಾನ", "Farming alerts": "ಕೃಷಿ ಎಚ್ಚರಿಕೆಗಳು", "Quick access": "ತ್ವರಿತ ಪ್ರವೇಶ",
    "Choose a location above to see today's weather.": "ಇಂದಿನ ಹವಾಮಾನ ನೋಡಲು ಮೇಲೆ ಸ್ಥಳ ಆಯ್ಕೆಮಾಡಿ.",
    "Alerts appear here once a location is selected.": "ಸ್ಥಳ ಆಯ್ಕೆ ಮಾಡಿದ ಮೇಲೆ ಎಚ್ಚರಿಕೆಗಳು ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ.",
    "Live conditions and a 5-day forecast with farming alerts.": "ಈಗಿನ ಹವಾಮಾನ ಮತ್ತು ಕೃಷಿ ಎಚ್ಚರಿಕೆಗಳೊಂದಿಗೆ 5 ದಿನಗಳ ಮುನ್ಸೂಚನೆ.",
    "Record costs per crop and see where your money goes.": "ಪ್ರತಿ ಬೆಳೆಯ ವೆಚ್ಚ ದಾಖಲಿಸಿ ಮತ್ತು ನಿಮ್ಮ ಹಣ ಎಲ್ಲಿಗೆ ಹೋಗುತ್ತದೆ ಎಂದು ನೋಡಿ.",
    "Mandi prices with minimum, maximum and modal rates.": "ಕನಿಷ್ಠ, ಗರಿಷ್ಠ ಮತ್ತು ಸಾಮಾನ್ಯ (ಮೋಡಲ್) ದರಗಳೊಂದಿಗೆ ಮಂಡಿ ಬೆಲೆಗಳು.",
    "Photograph a leaf and get the likely disease, treatment and prevention tips.": "ಎಲೆಯ ಫೋಟೋ ತೆಗೆದು ಸಂಭವನೀಯ ರೋಗ, ಚಿಕಿತ್ಸೆ ಮತ್ತು ತಡೆಗಟ್ಟುವ ಸಲಹೆಗಳನ್ನು ಪಡೆಯಿರಿ.",
    "Enter soil and weather details to find the most suitable crop.": "ಅತ್ಯಂತ ಸೂಕ್ತ ಬೆಳೆ ಕಂಡುಹಿಡಿಯಲು ಮಣ್ಣು ಮತ್ತು ಹವಾಮಾನ ವಿವರಗಳನ್ನು ನಮೂದಿಸಿ.",
    "Select a location to see the forecast.": "ಮುನ್ಸೂಚನೆ ನೋಡಲು ಸ್ಥಳ ಆಯ್ಕೆಮಾಡಿ.",
    // weather
    "Current conditions and a 5-day forecast for your farm.": "ನಿಮ್ಮ ಜಮೀನಿನ ಈಗಿನ ಹವಾಮಾನ ಮತ್ತು 5 ದಿನಗಳ ಮುನ್ಸೂಚನೆ.",
    "Use my location": "ನನ್ನ ಸ್ಥಳ ಬಳಸಿ", "or type a place": "ಅಥವಾ ಸ್ಥಳದ ಹೆಸರು ಬರೆಯಿರಿ", Fill: "ತುಂಬಿಸಿ",
    "Search village, city or district (e.g. Mandya, Karnataka)": "ಗ್ರಾಮ, ನಗರ ಅಥವಾ ಜಿಲ್ಲೆ ಹುಡುಕಿ (ಉದಾ. ಮಂಡ್ಯ, ಕರ್ನಾಟಕ)",
    "Your location is only requested when you press the button. If you deny permission, type a place name instead.": "ನೀವು ಬಟನ್ ಒತ್ತಿದಾಗ ಮಾತ್ರ ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ಕೇಳಲಾಗುತ್ತದೆ. ಅನುಮತಿ ನಿರಾಕರಿಸಿದರೆ ಸ್ಥಳದ ಹೆಸರನ್ನು ಬರೆಯಿರಿ.",
    "Fetching weather...": "ಹವಾಮಾನ ಮಾಹಿತಿ ಪಡೆಯಲಾಗುತ್ತಿದೆ...", "Waiting for location permission...": "ಸ್ಥಳದ ಅನುಮತಿಗಾಗಿ ಕಾಯಲಾಗುತ್ತಿದೆ...",
    "5-day forecast": "5 ದಿನಗಳ ಮುನ್ಸೂಚನೆ", "Temperature (°C)": "ತಾಪಮಾನ (°C)", "Expected rain (mm)": "ನಿರೀಕ್ಷಿತ ಮಳೆ (ಮಿ.ಮೀ)",
    Temperature: "ತಾಪಮಾನ", Humidity: "ಆರ್ದ್ರತೆ", Wind: "ಗಾಳಿ", "Wind speed": "ಗಾಳಿಯ ವೇಗ", "Rain chance today": "ಇಂದು ಮಳೆಯ ಸಾಧ್ಯತೆ",
    "Recent rain": "ಇತ್ತೀಚಿನ ಮಳೆ", Rainfall: "ಮಳೆ", Highest: "ಅತ್ಯಧಿಕ", Lowest: "ಅತ್ಯಲ್ಪ", Max: "ಗರಿಷ್ಠ", Min: "ಕನಿಷ್ಠ",
    "Heavy rainfall expected": "ಭಾರಿ ಮಳೆಯ ಸಾಧ್ಯತೆ", "Rain likely": "ಮಳೆ ಬರುವ ಸಾಧ್ಯತೆ", "Extreme heat": "ತೀವ್ರ ಬಿಸಿಲು", "Hot weather": "ಬಿಸಿ ವಾತಾವರಣ",
    "Frost risk": "ಹಿಮಪಾತದ ಅಪಾಯ", "Cold night": "ಚಳಿಯ ರಾತ್ರಿ", "Strong winds": "ಬಲವಾದ ಗಾಳಿ", "Fungal disease risk": "ಶಿಲೀಂಧ್ರ ರೋಗದ ಅಪಾಯ",
    "No weather warnings": "ಹವಾಮಾನ ಎಚ್ಚರಿಕೆ ಇಲ್ಲ",
    "Conditions look suitable for normal farm work over the next 5 days.": "ಮುಂದಿನ 5 ದಿನಗಳಲ್ಲಿ ಸಾಮಾನ್ಯ ಕೃಷಿ ಕೆಲಸಕ್ಕೆ ವಾತಾವರಣ ಸೂಕ್ತವಾಗಿದೆ.",
    "Sample data (DEMO_MODE is on). Remove DEMO_MODE from your .env file to see real weather.": "ಮಾದರಿ ದತ್ತಾಂಶ (DEMO_MODE ಆನ್ ಇದೆ). ನಿಜವಾದ ಹವಾಮಾನ ನೋಡಲು .env ಕಡತದಿಂದ DEMO_MODE ತೆಗೆಯಿರಿ.",
    "Clear Sky": "ಶುಭ್ರ ಆಕಾಶ", "Mainly Clear": "ಹೆಚ್ಚಾಗಿ ಶುಭ್ರ", "Partly Cloudy": "ಭಾಗಶಃ ಮೋಡ", Overcast: "ಮೋಡ ಕವಿದ ವಾತಾವರಣ",
    "Scattered Clouds": "ಚದುರಿದ ಮೋಡಗಳು", "Few Clouds": "ಕೆಲವು ಮೋಡಗಳು", "Broken Clouds": "ಛಿದ್ರ ಮೋಡಗಳು", "Overcast Clouds": "ದಟ್ಟ ಮೋಡಗಳು",
    Fog: "ಮಂಜು", "Rime Fog": "ಹಿಮ ಮಂಜು", Mist: "ಮಂಜು", Haze: "ಮಬ್ಬು", "Light Drizzle": "ಲಘು ತುಂತುರು", Drizzle: "ತುಂತುರು ಮಳೆ",
    "Dense Drizzle": "ದಟ್ಟ ತುಂತುರು", "Freezing Drizzle": "ಶೀತ ತುಂತುರು", "Light Rain": "ಲಘು ಮಳೆ", "Moderate Rain": "ಮಧ್ಯಮ ಮಳೆ",
    "Heavy Rain": "ಭಾರಿ ಮಳೆ", "Freezing Rain": "ಶೀತ ಮಳೆ", "Light Snow": "ಲಘು ಹಿಮ", Snow: "ಹಿಮ", "Heavy Snow": "ಭಾರಿ ಹಿಮ", "Snow Grains": "ಹಿಮ ಕಣಗಳು",
    "Light Rain Showers": "ಲಘು ಮಳೆ ಸಿಂಚನ", "Rain Showers": "ಮಳೆ ಸಿಂಚನ", "Shower Rain": "ಮಳೆ ಸಿಂಚನ", "Violent Rain Showers": "ತೀವ್ರ ಮಳೆ ಸಿಂಚನ",
    "Snow Showers": "ಹಿಮ ಸಿಂಚನ", "Heavy Snow Showers": "ಭಾರಿ ಹಿಮ ಸಿಂಚನ", Thunderstorm: "ಗುಡುಗು ಸಹಿತ ಮಳೆ",
    "Thunderstorm With Hail": "ಆಲಿಕಲ್ಲು ಸಹಿತ ಗುಡುಗು ಮಳೆ", "Heavy Thunderstorm": "ಭಾರಿ ಗುಡುಗು ಮಳೆ",
    "Thunderstorm With Heavy Hail": "ಭಾರಿ ಆಲಿಕಲ್ಲು ಸಹಿತ ಗುಡುಗು ಮಳೆ", Unknown: "ಗೊತ್ತಿಲ್ಲ",
    "Location not found.": "ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ.", "Provide a location name or GPS coordinates.": "ಸ್ಥಳದ ಹೆಸರು ಅಥವಾ GPS ಸ್ಥಾನ ನೀಡಿ.",
    "Could not reach the weather service. Check your internet connection and try again.": "ಹವಾಮಾನ ಸೇವೆಯನ್ನು ತಲುಪಲಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    "OpenWeatherMap rejected the API key (new keys can take up to 2 hours to activate).": "OpenWeatherMap API ಕೀಯನ್ನು ತಿರಸ್ಕರಿಸಿದೆ (ಹೊಸ ಕೀ ಸಕ್ರಿಯವಾಗಲು 2 ಗಂಟೆಯವರೆಗೆ ಸಮಯ ಬೇಕಾಗಬಹುದು).",
    "Location permission was denied. You can type your village or city instead.": "ಸ್ಥಳದ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ಬದಲಿಗೆ ನಿಮ್ಮ ಗ್ರಾಮ ಅಥವಾ ನಗರದ ಹೆಸರು ಬರೆಯಿರಿ.",
    "Could not get your location. You can type your village or city instead.": "ನಿಮ್ಮ ಸ್ಥಳ ಪಡೆಯಲಾಗಲಿಲ್ಲ. ಬದಲಿಗೆ ನಿಮ್ಮ ಗ್ರಾಮ ಅಥವಾ ನಗರದ ಹೆಸರು ಬರೆಯಿರಿ.",
    "This browser does not support GPS location.": "ಈ ಬ್ರೌಸರ್ GPS ಸ್ಥಳವನ್ನು ಬೆಂಬಲಿಸುವುದಿಲ್ಲ.",
    // expenses
    "Record what you spend on each crop and see where your money goes.": "ಪ್ರತಿ ಬೆಳೆಗೆ ಖರ್ಚು ಮಾಡಿದ್ದನ್ನು ದಾಖಲಿಸಿ ಮತ್ತು ನಿಮ್ಮ ಹಣ ಎಲ್ಲಿಗೆ ಹೋಗುತ್ತದೆ ಎಂದು ನೋಡಿ.",
    "Total farming investment": "ಒಟ್ಟು ಕೃಷಿ ಹೂಡಿಕೆ", "This year": "ಈ ವರ್ಷ", "This month": "ಈ ತಿಂಗಳು", Records: "ದಾಖಲೆಗಳು",
    "Add an expense": "ವೆಚ್ಚ ಸೇರಿಸಿ", "Edit record": "ದಾಖಲೆ ತಿದ್ದಿ", "Cancel edit": "ತಿದ್ದುವಿಕೆ ರದ್ದುಮಾಡಿ", "Save record": "ದಾಖಲೆ ಉಳಿಸಿ",
    "Crop name *": "ಬೆಳೆಯ ಹೆಸರು *", "e.g. Tomato": "ಉದಾ. ಟೊಮೆಟೊ", "Land area (acres)": "ಭೂಮಿಯ ವಿಸ್ತೀರ್ಣ (ಎಕರೆ)", "Date of expense *": "ವೆಚ್ಚದ ದಿನಾಂಕ *",
    "Seeds cost (Rs)": "ಬೀಜದ ವೆಚ್ಚ (ರೂ.)", "Fertilizer cost (Rs)": "ಗೊಬ್ಬರದ ವೆಚ್ಚ (ರೂ.)", "Pesticide cost (Rs)": "ಕೀಟನಾಶಕದ ವೆಚ್ಚ (ರೂ.)",
    "Labor cost (Rs)": "ಕೂಲಿ ವೆಚ್ಚ (ರೂ.)", "Irrigation cost (Rs)": "ನೀರಾವರಿ ವೆಚ್ಚ (ರೂ.)", "Equipment cost (Rs)": "ಉಪಕರಣಗಳ ವೆಚ್ಚ (ರೂ.)",
    "Other expenses (Rs)": "ಇತರೆ ವೆಚ್ಚ (ರೂ.)", "Total (auto)": "ಒಟ್ಟು (ಸ್ವಯಂ)", "Notes (optional)": "ಟಿಪ್ಪಣಿ (ಐಚ್ಛಿಕ)",
    "Expense breakdown": "ವೆಚ್ಚದ ವಿವರ", "Crop-wise expenses": "ಬೆಳೆವಾರು ವೆಚ್ಚ", "Monthly expenses": "ತಿಂಗಳ ವೆಚ್ಚ", "Farm record history": "ಕೃಷಿ ದಾಖಲೆ ಇತಿಹಾಸ",
    "Rain (mm)": "ಮಳೆ (ಮಿ.ಮೀ)", "Total spent (Rs)": "ಒಟ್ಟು ಖರ್ಚು (ರೂ.)", Date: "ದಿನಾಂಕ", Crop: "ಬೆಳೆ", Area: "ವಿಸ್ತೀರ್ಣ", Seeds: "ಬೀಜ", Fertilizer: "ಗೊಬ್ಬರ", Pesticide: "ಕೀಟನಾಶಕ",
    Labor: "ಕೂಲಿ", Irrigation: "ನೀರಾವರಿ", Equipment: "ಉಪಕರಣ", Other: "ಇತರೆ", "Fert.": "ಗೊಬ್ಬ.", "Pest.": "ಕೀಟ.", "Equip.": "ಉಪಕ.", "Irrig.": "ನೀರಾ.",
    Total: "ಒಟ್ಟು", "No records yet. Add your first expense above.": "ಇನ್ನೂ ದಾಖಲೆಗಳಿಲ್ಲ. ಮೇಲೆ ನಿಮ್ಮ ಮೊದಲ ವೆಚ್ಚ ಸೇರಿಸಿ.",
    "Record saved": "ದಾಖಲೆ ಉಳಿಸಲಾಗಿದೆ", "Record updated": "ದಾಖಲೆ ನವೀಕರಿಸಲಾಗಿದೆ", "Record deleted": "ದಾಖಲೆ ಅಳಿಸಲಾಗಿದೆ",
    "Delete this record? This cannot be undone.": "ಈ ದಾಖಲೆಯನ್ನು ಅಳಿಸಬೇಕೆ? ಇದನ್ನು ಹಿಂದಕ್ಕೆ ಪಡೆಯಲಾಗುವುದಿಲ್ಲ.",
    "Please log in.": "ದಯವಿಟ್ಟು ಲಾಗಿನ್ ಮಾಡಿ.", "Please log in to continue.": "ಮುಂದುವರಿಯಲು ದಯವಿಟ್ಟು ಲಾಗಿನ್ ಮಾಡಿ.",
    "Could not reach the server. Check your connection.": "ಸರ್ವರ್ ತಲುಪಲಾಗಲಿಲ್ಲ. ನಿಮ್ಮ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ.",
    Jan: "ಜನ", Feb: "ಫೆಬ್ರ", Mar: "ಮಾರ್ಚ್", Apr: "ಏಪ್ರಿ", May: "ಮೇ", Jun: "ಜೂನ್", Jul: "ಜುಲೈ", Aug: "ಆಗ", Sep: "ಸೆಪ್ಟೆಂ", Oct: "ಅಕ್ಟೋ", Nov: "ನವೆಂ", Dec: "ಡಿಸೆಂ",
    // market
    "Mandi prices from Agmarknet (data.gov.in). All prices are in Rs per quintal (100 kg).": "Agmarknet (data.gov.in) ನಿಂದ ಮಂಡಿ ಬೆಲೆಗಳು. ಎಲ್ಲಾ ಬೆಲೆಗಳು ಕ್ವಿಂಟಾಲ್‌ಗೆ (100 ಕೆ.ಜಿ) ರೂಪಾಯಿಗಳಲ್ಲಿವೆ.",
    "Search crop": "ಬೆಳೆ ಹುಡುಕಿ", "e.g. tomato, wheat, onion": "ಉದಾ. ಟೊಮೆಟೊ, ಗೋಧಿ, ಈರುಳ್ಳಿ", Category: "ವರ್ಗ", State: "ರಾಜ್ಯ", "Market location": "ಮಾರುಕಟ್ಟೆ ಸ್ಥಳ",
    All: "ಎಲ್ಲಾ", "All states": "ಎಲ್ಲಾ ರಾಜ್ಯಗಳು", "All markets": "ಎಲ್ಲಾ ಮಾರುಕಟ್ಟೆಗಳು", Market: "ಮಾರುಕಟ್ಟೆ", Modal: "ಸಾಮಾನ್ಯ (ಮೋಡಲ್)", Change: "ಬದಲಾವಣೆ", "No change": "ಬದಲಾವಣೆ ಇಲ್ಲ",
    "Fetching market prices...": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳನ್ನು ಪಡೆಯಲಾಗುತ್ತಿದೆ...", "No prices match these filters.": "ಈ ಫಿಲ್ಟರ್‌ಗಳಿಗೆ ಹೊಂದುವ ಬೆಲೆಗಳಿಲ್ಲ.",
    "Latest market update:": "ಇತ್ತೀಚಿನ ಮಾರುಕಟ್ಟೆ ನವೀಕರಣ:", "Live prices from Agmarknet via data.gov.in.": "data.gov.in ಮೂಲಕ Agmarknet ನಿಂದ ನೇರ ಬೆಲೆಗಳು.",
    "Change compares the modal price with the previous update stored for the same crop and market. It shows \"-\" until a second update has been recorded.": "ಬದಲಾವಣೆಯು ಅದೇ ಬೆಳೆ ಮತ್ತು ಮಾರುಕಟ್ಟೆಗೆ ಉಳಿಸಿದ ಹಿಂದಿನ ನವೀಕರಣದೊಂದಿಗೆ ಸಾಮಾನ್ಯ ಬೆಲೆಯನ್ನು ಹೋಲಿಸುತ್ತದೆ. ಎರಡನೇ ನವೀಕರಣ ದಾಖಲಾಗುವವರೆಗೆ \"-\" ತೋರಿಸುತ್ತದೆ.",
    "No DATA_GOV_API_KEY is configured, so these are SAMPLE prices for demonstration only.": "DATA_GOV_API_KEY ಹೊಂದಿಸಿಲ್ಲ, ಆದ್ದರಿಂದ ಇವು ಪ್ರಾತ್ಯಕ್ಷಿಕೆಗಾಗಿ ಮಾತ್ರ ಇರುವ ಮಾದರಿ ಬೆಲೆಗಳು.",
    "DEMO_MODE is on, so these are SAMPLE prices for demonstration only.": "DEMO_MODE ಆನ್ ಇದೆ, ಆದ್ದರಿಂದ ಇವು ಪ್ರಾತ್ಯಕ್ಷಿಕೆಗಾಗಿ ಮಾತ್ರ ಇರುವ ಮಾದರಿ ಬೆಲೆಗಳು.",
    "data.gov.in rejected the API key": "data.gov.in API ಕೀಯನ್ನು ತಿರಸ್ಕರಿಸಿದೆ", "data.gov.in took too long to answer": "data.gov.in ಉತ್ತರಿಸಲು ತುಂಬಾ ಸಮಯ ತೆಗೆದುಕೊಂಡಿತು",
    "could not reach data.gov.in": "data.gov.in ತಲುಪಲಾಗಲಿಲ್ಲ", "unexpected response from data.gov.in": "data.gov.in ನಿಂದ ನಿರೀಕ್ಷಿಸದ ಉತ್ತರ ಬಂದಿದೆ",
    // disease
    "Plant Disease Detection": "ಸಸ್ಯ ರೋಗ ಪತ್ತೆ", "1. Add a leaf photo": "1. ಎಲೆಯ ಫೋಟೋ ಸೇರಿಸಿ", "2. Result": "2. ಫಲಿತಾಂಶ",
    "Upload or capture a clear photo of one leaf. A CNN model trained on the PlantVillage dataset will suggest the likely disease.": "ಒಂದು ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ತೆಗೆಯಿರಿ. PlantVillage ದತ್ತಾಂಶದಲ್ಲಿ ತರಬೇತಿ ಪಡೆದ CNN ಮಾದರಿ ಸಂಭವನೀಯ ರೋಗವನ್ನು ಸೂಚಿಸುತ್ತದೆ.",
    "Click to upload a photo": "ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಲು ಕ್ಲಿಕ್ ಮಾಡಿ", "JPG or PNG, up to 8 MB": "JPG ಅಥವಾ PNG, 8 MB ವರೆಗೆ", "Take photo": "ಫೋಟೋ ತೆಗೆಯಿರಿ",
    "Use webcam": "ವೆಬ್‌ಕ್ಯಾಮ್ ಬಳಸಿ", Capture: "ಸೆರೆಹಿಡಿಯಿರಿ", "Analyze leaf": "ಎಲೆ ವಿಶ್ಲೇಷಿಸಿ", "Analyzing leaf...": "ಎಲೆಯನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...",
    "Tips: one leaf, daylight, plain background, leaf fills most of the frame, camera in focus.": "ಸಲಹೆ: ಒಂದೇ ಎಲೆ, ಹಗಲು ಬೆಳಕು, ಸರಳ ಹಿನ್ನೆಲೆ, ಎಲೆ ಚೌಕಟ್ಟಿನ ಹೆಚ್ಚಿನ ಭಾಗ ತುಂಬಿರಲಿ, ಕ್ಯಾಮೆರಾ ಫೋಕಸ್ ಆಗಿರಲಿ.",
    "Your result will appear here after you analyze a photo.": "ಫೋಟೋ ವಿಶ್ಲೇಷಿಸಿದ ನಂತರ ನಿಮ್ಮ ಫಲಿತಾಂಶ ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತದೆ.",
    "Photo ready. Press \"Analyze leaf\".": "ಫೋಟೋ ಸಿದ್ಧವಾಗಿದೆ. \"ಎಲೆ ವಿಶ್ಲೇಷಿಸಿ\" ಒತ್ತಿ.", "Please upload another photo": "ದಯವಿಟ್ಟು ಇನ್ನೊಂದು ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
    "Low-confidence guesses (not a diagnosis):": "ಕಡಿಮೆ ವಿಶ್ವಾಸದ ಊಹೆಗಳು (ರೋಗನಿರ್ಣಯವಲ್ಲ):", "Healthy leaf": "ಆರೋಗ್ಯಕರ ಎಲೆ", Confidence: "ವಿಶ್ವಾಸ",
    Symptoms: "ಲಕ್ಷಣಗಳು", "Suggested treatment": "ಸೂಚಿತ ಚಿಕಿತ್ಸೆ", "Prevention tips": "ತಡೆಗಟ್ಟುವ ಸಲಹೆಗಳು",
    "This is an AI estimate. Confirm with a local agriculture expert before spraying chemicals.": "ಇದು AI ಅಂದಾಜು. ರಾಸಾಯನಿಕ ಸಿಂಪಡಿಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರೊಂದಿಗೆ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
    "Please choose an image file.": "ದಯವಿಟ್ಟು ಒಂದು ಚಿತ್ರ ಕಡತವನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    "Camera could not be opened. Allow camera access or upload a photo instead.": "ಕ್ಯಾಮೆರಾ ತೆರೆಯಲಾಗಲಿಲ್ಲ. ಕ್ಯಾಮೆರಾ ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ಬದಲಿಗೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    "The image is too small. Please upload a larger, closer photo of the leaf.": "ಚಿತ್ರ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿದೆ. ದಯವಿಟ್ಟು ಎಲೆಯ ದೊಡ್ಡ, ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    "The photo is too dark. Take it in daylight.": "ಫೋಟೋ ತುಂಬಾ ಕತ್ತಲಾಗಿದೆ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ತೆಗೆಯಿರಿ.",
    "The photo is overexposed. Avoid direct glare.": "ಫೋಟೋದಲ್ಲಿ ಬೆಳಕು ಹೆಚ್ಚಾಗಿದೆ. ನೇರ ಪ್ರಖರ ಬೆಳಕನ್ನು ತಪ್ಪಿಸಿ.",
    "The photo looks blurry. Hold the phone steady and focus on a single leaf.": "ಫೋಟೋ ಮಸುಕಾಗಿದೆ. ಫೋನ್ ಸ್ಥಿರವಾಗಿ ಹಿಡಿದು ಒಂದೇ ಎಲೆಯ ಮೇಲೆ ಫೋಕಸ್ ಮಾಡಿ.",
    "That file could not be read as an image. Please upload a JPG or PNG photo.": "ಆ ಕಡತವನ್ನು ಚಿತ್ರವಾಗಿ ಓದಲಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು JPG ಅಥವಾ PNG ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    "Please upload a photo.": "ದಯವಿಟ್ಟು ಒಂದು ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    // crop
    "Enter your soil and weather conditions. A Random Forest model suggests the most suitable crop.": "ನಿಮ್ಮ ಮಣ್ಣು ಮತ್ತು ಹವಾಮಾನ ಪರಿಸ್ಥಿತಿಗಳನ್ನು ನಮೂದಿಸಿ. Random Forest ಮಾದರಿ ಅತ್ಯಂತ ಸೂಕ್ತ ಬೆಳೆಯನ್ನು ಸೂಚಿಸುತ್ತದೆ.",
    "Soil type": "ಮಣ್ಣಿನ ಪ್ರಕಾರ", "Not sure / skip": "ಖಚಿತವಿಲ್ಲ / ಬಿಟ್ಟುಬಿಡಿ",
    Alluvial: "ಮೆಕ್ಕಲು ಮಣ್ಣು", "Black (Regur)": "ಕಪ್ಪು ಮಣ್ಣು (ರೆಗುರ್)", Red: "ಕೆಂಪು ಮಣ್ಣು", Laterite: "ಜಂಬಿಟ್ಟಿಗೆ ಮಣ್ಣು", Sandy: "ಮರಳು ಮಣ್ಣು", Loamy: "ಗೋಡು (ಲೋಮ್) ಮಣ್ಣು", Clay: "ಜೇಡಿ ಮಣ್ಣು",
    "Nitrogen (N)": "ಸಾರಜನಕ (N)", "Phosphorus (P)": "ರಂಜಕ (P)", "Potassium (K)": "ಪೊಟ್ಯಾಶಿಯಂ (K)", "Soil pH": "ಮಣ್ಣಿನ pH", "Rainfall (mm)": "ಮಳೆ (ಮಿ.ಮೀ)",
    "Temperature (°C)_": "", "Humidity (%)": "ಆರ್ದ್ರತೆ (%)", "kg/ha": "ಕೆ.ಜಿ/ಹೆಕ್ಟೇರ್", "average per month": "ತಿಂಗಳ ಸರಾಸರಿ",
    "Don't know today's weather values?": "ಇಂದಿನ ಹವಾಮಾನ ಮೌಲ್ಯಗಳು ಗೊತ್ತಿಲ್ಲವೇ?",
    "Fills temperature and humidity from live weather. Rainfall is not auto-filled because forecasts only cover 5 days - enter your monthly average.": "ನೇರ ಹವಾಮಾನದಿಂದ ತಾಪಮಾನ ಮತ್ತು ಆರ್ದ್ರತೆ ತುಂಬಿಸುತ್ತದೆ. ಮುನ್ಸೂಚನೆ ಕೇವಲ 5 ದಿನಗಳದ್ದಾದ್ದರಿಂದ ಮಳೆಯನ್ನು ತುಂಬಿಸುವುದಿಲ್ಲ - ನಿಮ್ಮ ತಿಂಗಳ ಸರಾಸರಿ ನಮೂದಿಸಿ.",
    "Recommend Crop": "ಬೆಳೆ ಶಿಫಾರಸು ಮಾಡಿ", "Your recommendation will appear here.": "ನಿಮ್ಮ ಶಿಫಾರಸು ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತದೆ.", "Analysing conditions...": "ಪರಿಸ್ಥಿತಿಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...",
    "Best match": "ಅತ್ಯುತ್ತಮ ಹೊಂದಾಣಿಕೆ", "Other suitable crops": "ಇತರ ಸೂಕ್ತ ಬೆಳೆಗಳು", "Why this crop?": "ಈ ಬೆಳೆ ಏಕೆ?", "Things to watch": "ಗಮನಿಸಬೇಕಾದ ಅಂಶಗಳು", "None.": "ಯಾವುದೂ ಇಲ್ಲ.",
    Condition: "ಪರಿಸ್ಥಿತಿ", Yours: "ನಿಮ್ಮದು", "Ideal range": "ಸೂಕ್ತ ವ್ಯಾಪ್ತಿ", Ideal: "ಸೂಕ್ತ", "Too low": "ತುಂಬಾ ಕಡಿಮೆ", "Too high": "ತುಂಬಾ ಹೆಚ್ಚು",
    "Model: Random Forest trained on": "ಮಾದರಿ: Random Forest, ತರಬೇತಿ ದತ್ತಾಂಶ:", "and re-train for a model based on measured data.": "ಸೇರಿಸಿ ಮತ್ತು ಅಳೆದ ದತ್ತಾಂಶದ ಆಧಾರದ ಮಾದರಿಗಾಗಿ ಮರು ತರಬೇತಿ ನೀಡಿ.",
    "Loamy soil suits most crops, so it did not change the ranking.": "ಗೋಡು (ಲೋಮ್) ಮಣ್ಣು ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ ಸೂಕ್ತ, ಆದ್ದರಿಂದ ಶ್ರೇಣಿಯಲ್ಲಿ ಬದಲಾವಣೆ ಮಾಡಲಿಲ್ಲ.",
    "Temperature and humidity filled": "ತಾಪಮಾನ ಮತ್ತು ಆರ್ದ್ರತೆ ತುಂಬಿಸಲಾಗಿದೆ",
    // about / auth
    "About Smart Farming Assistant": "ಸ್ಮಾರ್ಟ್ ಫಾರ್ಮಿಂಗ್ ಅಸಿಸ್ಟೆಂಟ್ ಬಗ್ಗೆ", "An AI-based agriculture management system built to help farmers make better decisions.": "ರೈತರು ಉತ್ತಮ ನಿರ್ಧಾರ ತೆಗೆದುಕೊಳ್ಳಲು ಸಹಾಯ ಮಾಡುವ AI ಆಧಾರಿತ ಕೃಷಿ ನಿರ್ವಹಣಾ ವ್ಯವಸ್ಥೆ.",
    "What it does": "ಇದು ಏನು ಮಾಡುತ್ತದೆ", Technology: "ತಂತ್ರಜ್ಞಾನ", "Frontend:": "ಫ್ರಂಟ್‌ಎಂಡ್:", "Backend:": "ಬ್ಯಾಕ್‌ಎಂಡ್:", "Machine learning:": "ಯಂತ್ರ ಕಲಿಕೆ:", "Data sources:": "ದತ್ತಾಂಶ ಮೂಲಗಳು:",
    "Current status of each module": "ಪ್ರತಿ ವಿಭಾಗದ ಈಗಿನ ಸ್ಥಿತಿ", "Weather forecast_": "",
    "Language: use the English | ಕನ್ನಡ switch in the top bar. Disease treatment advice stays in English, and the Kannada wording has not yet been reviewed by a native speaker.": "ಭಾಷೆ: ಮೇಲಿನ ಪಟ್ಟಿಯ English | ಕನ್ನಡ ಬಟನ್ ಬಳಸಿ. ರೋಗ ಚಿಕಿತ್ಸೆಯ ಸಲಹೆ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿಯೇ ಇರುತ್ತದೆ, ಮತ್ತು ಕನ್ನಡ ಪದಗಳನ್ನು ಇನ್ನೂ ಕನ್ನಡ ಮಾತೃಭಾಷಿಕರು ಪರಿಶೀಲಿಸಿಲ್ಲ.",
    "The advice here is meant to support, not replace, local expertise. Confirm disease diagnoses and chemical treatments with your local Krishi Vigyan Kendra (KVK) or agriculture officer.": "ಇಲ್ಲಿನ ಸಲಹೆಗಳು ಸ್ಥಳೀಯ ಪರಿಣತಿಗೆ ಬೆಂಬಲ ನೀಡಲು ಮಾತ್ರ, ಅದಕ್ಕೆ ಬದಲಿಯಲ್ಲ. ರೋಗ ನಿರ್ಣಯ ಮತ್ತು ರಾಸಾಯನಿಕ ಚಿಕಿತ್ಸೆಯನ್ನು ನಿಮ್ಮ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ (KVK) ಅಥವಾ ಕೃಷಿ ಅಧಿಕಾರಿಯೊಂದಿಗೆ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
    "Weather forecast ": "", "Welcome back": "ಮರಳಿ ಸ್ವಾಗತ", "Log in to keep your farm expense records.": "ನಿಮ್ಮ ಕೃಷಿ ವೆಚ್ಚದ ದಾಖಲೆಗಳನ್ನು ಉಳಿಸಲು ಲಾಗಿನ್ ಮಾಡಿ.",
    "New here?": "ಹೊಸಬರೇ?", "Create an account": "ಖಾತೆ ತೆರೆಯಿರಿ", "Create your account": "ನಿಮ್ಮ ಖಾತೆ ತೆರೆಯಿರಿ", "Already registered?": "ಈಗಾಗಲೇ ನೋಂದಾಯಿಸಿದ್ದೀರಾ?",
    "Your name": "ನಿಮ್ಮ ಹೆಸರು", Email: "ಇಮೇಲ್", Password: "ಪಾಸ್‌ವರ್ಡ್", "Password (6+ characters)": "ಪಾಸ್‌ವರ್ಡ್ (6+ ಅಕ್ಷರಗಳು)",
    "Your expense records are saved to your account.": "ನಿಮ್ಮ ವೆಚ್ಚದ ದಾಖಲೆಗಳು ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ಉಳಿಸಲ್ಪಡುತ್ತವೆ.",
    "Incorrect email or password.": "ಇಮೇಲ್ ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್ ತಪ್ಪಾಗಿದೆ.",
    "Enter your name, a valid email and a password of at least 6 characters.": "ನಿಮ್ಮ ಹೆಸರು, ಸರಿಯಾದ ಇಮೇಲ್ ಮತ್ತು ಕನಿಷ್ಠ 6 ಅಕ್ಷರಗಳ ಪಾಸ್‌ವರ್ಡ್ ನಮೂದಿಸಿ.",
    "An account with this email already exists. Please log in.": "ಈ ಇಮೇಲ್‌ನೊಂದಿಗೆ ಖಾತೆ ಈಗಾಗಲೇ ಇದೆ. ದಯವಿಟ್ಟು ಲಾಗಿನ್ ಮಾಡಿ.",
    Cereals: "ಧಾನ್ಯಗಳು", Pulses: "ದ್ವಿದಳ ಧಾನ್ಯಗಳು", Vegetables: "ತರಕಾರಿಗಳು", Fruits: "ಹಣ್ಣುಗಳು", Oilseeds: "ಎಣ್ಣೆಕಾಳುಗಳು", Spices: "ಸಂಬಾರ ಪದಾರ್ಥಗಳು", "Fibre & Cash crops": "ನಾರು ಮತ್ತು ವಾಣಿಜ್ಯ ಬೆಳೆಗಳು", Others: "ಇತರೆ", Dashboard: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", India: "ಭಾರತ",
    // places (sample data); live place names stay as returned by the service
    Karnataka: "ಕರ್ನಾಟಕ", "Tamil Nadu": "ತಮಿಳುನಾಡು", Maharashtra: "ಮಹಾರಾಷ್ಟ್ರ", "Andhra Pradesh": "ಆಂಧ್ರ ಪ್ರದೇಶ", Telangana: "ತೆಲಂಗಾಣ", Gujarat: "ಗುಜರಾತ್",
    "Madhya Pradesh": "ಮಧ್ಯ ಪ್ರದೇಶ", Mandya: "ಮಂಡ್ಯ", Kolar: "ಕೋಲಾರ", Hassan: "ಹಾಸನ", Davangere: "ದಾವಣಗೆರೆ", Kalaburagi: "ಕಲಬುರಗಿ", Bangalore: "ಬೆಂಗಳೂರು",
    Guntur: "ಗುಂಟೂರು", Indore: "ಇಂದೋರ್", Nagpur: "ನಾಗ್ಪುರ", Nizamabad: "ನಿಜಾಮಾಬಾದ್", Rajkot: "ರಾಜ್‌ಕೋಟ್", Theni: "ತೇಣಿ", "Sample location": "ಮಾದರಿ ಸ್ಥಳ"
  };
  delete exact["Temperature (°C)_"]; delete exact["Weather forecast_"]; delete exact["Weather forecast "];

  // Longer sentences that can appear inside bigger messages
  const subs = [
    ["TensorFlow is not installed (pip install tensorflow, Python 3.10 to 3.12).", "TensorFlow ಸ್ಥಾಪಿಸಿಲ್ಲ (pip install tensorflow, Python 3.10 ರಿಂದ 3.12)."],
    ["No trained model found. Train one with 'python ml/train_disease.py <PlantVillage folder>' and restart the app.", "ತರಬೇತಿ ಪಡೆದ ಮಾದರಿ ಸಿಗಲಿಲ್ಲ. 'python ml/train_disease.py <PlantVillage ಫೋಲ್ಡರ್>' ಬಳಸಿ ತರಬೇತಿ ನೀಡಿ ಮತ್ತು ಆ್ಯಪ್ ಮರುಪ್ರಾರಂಭಿಸಿ."],
    ["the trained disease model is not set up yet, so no diagnosis will be made.", "ತರಬೇತಿ ಪಡೆದ ರೋಗ ಪತ್ತೆ ಮಾದರಿ ಇನ್ನೂ ಸಿದ್ಧವಾಗಿಲ್ಲ, ಆದ್ದರಿಂದ ಯಾವುದೇ ರೋಗನಿರ್ಣಯ ಮಾಡಲಾಗುವುದಿಲ್ಲ."],
    ["Disease detection is in demonstration mode, so no diagnosis was made.", "ರೋಗ ಪತ್ತೆ ಪ್ರಾತ್ಯಕ್ಷಿಕೆ ಸ್ಥಿತಿಯಲ್ಲಿದೆ, ಆದ್ದರಿಂದ ಯಾವುದೇ ರೋಗನಿರ್ಣಯ ಮಾಡಿಲ್ಲ."],
    ["See the README, section \"Train the disease detection model\".", "README ನ \"Train the disease detection model\" ವಿಭಾಗ ನೋಡಿ."],
    ["Please upload another clear, well-lit photo of a single leaf against a plain background.", "ದಯವಿಟ್ಟು ಸರಳ ಹಿನ್ನೆಲೆಯಲ್ಲಿ ಒಂದೇ ಎಲೆಯ ಸ್ಪಷ್ಟ, ಚೆನ್ನಾಗಿ ಬೆಳಕಿರುವ ಇನ್ನೊಂದು ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."],
    [" Remove DEMO_MODE from your .env file to see real weather.", " ನಿಜವಾದ ಹವಾಮಾನ ನೋಡಲು .env ಕಡತದಿಂದ DEMO_MODE ತೆಗೆಯಿರಿ."],
    ["showing labelled sample data.", "ಹೆಸರಿಸಿದ ಮಾದರಿ ದತ್ತಾಂಶ ತೋರಿಸಲಾಗುತ್ತಿದೆ."],
    ["No DATA_GOV_API_KEY in .env", ".env ನಲ್ಲಿ DATA_GOV_API_KEY ಇಲ್ಲ"], ["DEMO_MODE is on", "DEMO_MODE ಆನ್ ಇದೆ"]
  ];

  const D = "(\\d{4}-\\d{2}-\\d{2})";
  const N = "([\\d.]+)";
  const patterns = [
    // page titles
    // places: "Mandya district, Karnataka, India" -> each comma part translated when known
    [/^([^,]+(?:, [^,]+)+)$/, (t, all) => { let hit = false; const out = all.split(", ").map(x => { const y = t(x); if (y !== x) hit = true; return y; }); return hit ? out.join(", ") : null; }],
    [/^(.+) district$/, (t, d) => KN_PLACE(d) ? KN_PLACE(d) + " ಜಿಲ್ಲೆ" : null],
    [/^(-?[\d.]+) (kg\/ha)$/, (t, n, u) => `${n} ${unit(u)}`],
    [/^(.+) - Smart Farming Assistant$/, (t, a) => t(a) + " - ಸ್ಮಾರ್ಟ್ ಫಾರ್ಮಿಂಗ್ ಅಸಿಸ್ಟೆಂಟ್"],
    [/^Welcome, (.+)$/, (t, n) => "ಸ್ವಾಗತ, " + n],
    // weather
    [new RegExp("^" + D + ": (.+)$"), (t, d, rest) => d + ": " + t(rest)],
    [new RegExp("^about " + N + " mm of rain \\((\\d+)% chance\\)\\. Avoid spraying and fertilizer application; check field drainage\\.$"), (t, n, p) => `ಸುಮಾರು ${n} ಮಿ.ಮೀ ಮಳೆ (${p}% ಸಾಧ್ಯತೆ). ಸಿಂಪಡಣೆ ಮತ್ತು ಗೊಬ್ಬರ ಹಾಕುವುದನ್ನು ತಪ್ಪಿಸಿ; ಹೊಲದಿಂದ ನೀರು ಹೊರಹೋಗುವ ವ್ಯವಸ್ಥೆ ಪರಿಶೀಲಿಸಿ.`],
    [new RegExp("^about " + N + " mm \\((\\d+)% chance\\)\\. Spray and fertilize on a drier day\\.$"), (t, n, p) => `ಸುಮಾರು ${n} ಮಿ.ಮೀ (${p}% ಸಾಧ್ಯತೆ). ಒಣ ದಿನದಂದು ಸಿಂಪಡಣೆ ಮತ್ತು ಗೊಬ್ಬರ ಹಾಕಿ.`],
    [new RegExp("^up to " + N + "°C\\. Irrigate in the early morning or evening and protect young plants\\.$"), (t, n) => `${n}°C ವರೆಗೆ. ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ನೀರಾವರಿ ಮಾಡಿ ಮತ್ತು ಎಳೆಯ ಸಸಿಗಳನ್ನು ರಕ್ಷಿಸಿ.`],
    [new RegExp("^up to " + N + "°C\\. Increase irrigation frequency\\.$"), (t, n) => `${n}°C ವರೆಗೆ. ನೀರಾವರಿಯ ಆವರ್ತನ ಹೆಚ್ಚಿಸಿ.`],
    [new RegExp("^as low as (-?" + N + ")°C\\. Cover sensitive crops at night\\.$"), (t, n) => `${n}°C ವರೆಗೆ ಇಳಿಯಬಹುದು. ರಾತ್ರಿ ಸೂಕ್ಷ್ಮ ಬೆಳೆಗಳನ್ನು ಮುಚ್ಚಿ.`],
    [new RegExp("^as low as (-?" + N + ")°C\\. Watch cold-sensitive crops\\.$"), (t, n) => `${n}°C ವರೆಗೆ ಇಳಿಯಬಹುದು. ಚಳಿಗೆ ಸೂಕ್ಷ್ಮವಾದ ಬೆಳೆಗಳ ಬಗ್ಗೆ ಗಮನವಿರಲಿ.`],
    [new RegExp("^gusts up to " + N + " km/h\\. Do not spray; support tall crops\\.$"), (t, n) => `ಗಾಳಿಯ ರಭಸ ${n} ಕಿ.ಮೀ/ಗಂ ವರೆಗೆ. ಸಿಂಪಡಿಸಬೇಡಿ; ಎತ್ತರದ ಬೆಳೆಗಳಿಗೆ ಆಧಾರ ಕೊಡಿ.`],
    [new RegExp("^warm and very humid \\((\\d+)%\\)\\. Inspect leaves for spots or mildew\\.$"), (t, n) => `ಬೆಚ್ಚಗಿನ ಮತ್ತು ಅತಿ ತೇವಾಂಶದ ವಾತಾವರಣ (${n}%). ಎಲೆಗಳ ಮೇಲೆ ಚುಕ್ಕೆ ಅಥವಾ ಬೂಷ್ಟು ಇದೆಯೇ ಪರಿಶೀಲಿಸಿ.`],
    [new RegExp("^Right now it is " + N + "°C\\.$"), (t, n) => `ಈಗ ತಾಪಮಾನ ${n}°C ಇದೆ.`],
    [/^(.+?)(?: -|,) feels like (-?[\d.]+)°C$/, (t, c, n) => `${t(c)}, ಅನುಭವಕ್ಕೆ ಬರುವ ತಾಪಮಾನ ${n}°C`],
    [/^Live data from (.+), updated (.+)\.$/, (t, s, tm) => `${s} ನಿಂದ ನೇರ ಮಾಹಿತಿ, ${tm} ಕ್ಕೆ ನವೀಕರಿಸಲಾಗಿದೆ.`],
    [/^using the (.+) API\.$/, (t, s) => `${s} API ಬಳಸಲಾಗುತ್ತಿದೆ.`],
    [/^Could not find "(.+)"\. Try .*$/, (t, q) => `"${q}" ಸಿಗಲಿಲ್ಲ. ರಾಜ್ಯ ಅಥವಾ ಹತ್ತಿರದ ಪಟ್ಟಣದ ಹೆಸರನ್ನೂ ಸೇರಿಸಿ ಪ್ರಯತ್ನಿಸಿ.`],
    [/^Weather service error \((\d+)\)\.$/, (t, c) => `ಹವಾಮಾನ ಸೇವೆಯ ದೋಷ (${c}).`],
    [/^Request failed \((\d+)\)$/, (t, c) => `ವಿನಂತಿ ವಿಫಲವಾಯಿತು (${c})`],
    [/^([\d.]+) km\/h$/, (t, n) => `${n} ಕಿ.ಮೀ/ಗಂ`],
    [/^([\d.]+) mm( \(\d+%\))?$/, (t, n, p) => `${n} ಮಿ.ಮೀ${p || ""}`],
    [/^(\d+)% humidity$/, (t, n) => `${n}% ಆರ್ದ್ರತೆ`],
    [/^Rs ([\d,]+)$/, (t, n) => `ರೂ. ${n}`],
    [/^(-?[\d.]+) to (-?[\d.]+)( kg\/ha| °C| %| mm)?$/, (t, a, b, u) => `${a} ರಿಂದ ${b}${sp(u)}`],
    // expenses
    [/^Spent in (\d{4}) \(Rs\)$/, (t, y) => `${y} ರಲ್ಲಿ ಖರ್ಚು (ರೂ.)`],
    [/^Yearly totals - (.*)$/, (t, r) => `ವಾರ್ಷಿಕ ಒಟ್ಟು - ${r}`],
    // market
    [/^- fetched (.+) - (\d+) results?(?: \(showing (\d+)\))?( - Showing the latest batch only\. Pick a state or search a crop to see everything for it\.)?$/, (t, when, n, s, part) => `- ${when} ಕ್ಕೆ ಪಡೆಯಲಾಗಿದೆ - ${n} ಫಲಿತಾಂಶ${s ? ` (${s} ತೋರಿಸಲಾಗಿದೆ)` : ""}${part ? " - ಇತ್ತೀಚಿನ ಒಂದು ಗುಂಪನ್ನು ಮಾತ್ರ ತೋರಿಸಲಾಗಿದೆ. ಎಲ್ಲವನ್ನೂ ನೋಡಲು ರಾಜ್ಯ ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಬೆಳೆ ಹುಡುಕಿ." : ""}`],
    [/^(.*) - (Cereals|Pulses|Vegetables|Fruits|Oilseeds|Spices|Fibre & Cash crops|Others)$/, (t, v, c) => `${v} - ${CATS[c]}`],
    [/^Live prices could not be fetched \((.+)\)\. Showing SAMPLE prices for demonstration only\.$/, (t, r) => `ನೇರ ಬೆಲೆಗಳನ್ನು ಪಡೆಯಲಾಗಲಿಲ್ಲ (${t(r)}). ಪ್ರಾತ್ಯಕ್ಷಿಕೆಗಾಗಿ ಮಾತ್ರ ಮಾದರಿ ಬೆಲೆಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.`],
    [/^- No DATA_GOV_API_KEY in \.env; showing labelled sample data\.$/, () => "- .env ನಲ್ಲಿ DATA_GOV_API_KEY ಇಲ್ಲ; ಹೆಸರಿಸಿದ ಮಾದರಿ ದತ್ತಾಂಶ ತೋರಿಸಲಾಗುತ್ತಿದೆ."],
    // about page
    [/^- live conditions and a 5-day forecast from Open-Meteo.*$/, () => "- Open-Meteo (ಅಥವಾ ಕೀ ಸೇರಿಸಿದರೆ OpenWeatherMap) ನಿಂದ ನೇರ ಹವಾಮಾನ ಮತ್ತು 5 ದಿನಗಳ ಮುನ್ಸೂಚನೆ, ಭಾರಿ ಮಳೆ, ಬಿಸಿಲು, ಚಳಿ ಮತ್ತು ಬಲವಾದ ಗಾಳಿಯ ಎಚ್ಚರಿಕೆಗಳೊಂದಿಗೆ."],
    [/^- store costs per crop in a database.*$/, () => "- ಪ್ರತಿ ಬೆಳೆಯ ವೆಚ್ಚವನ್ನು ಡೇಟಾಬೇಸ್‌ನಲ್ಲಿ ಉಳಿಸಿ; ಬೆಳೆವಾರು, ತಿಂಗಳವಾರು ಮತ್ತು ವಾರ್ಷಿಕ ಚಾರ್ಟ್‌ಗಳನ್ನು ನೋಡಿ."],
    [/^- mandi prices from Agmarknet via data\.gov\.in.*$/, () => "- data.gov.in ಮೂಲಕ Agmarknet ನ ಮಂಡಿ ಬೆಲೆಗಳು, ನವೀಕರಣಗಳ ನಡುವಿನ ಬೆಲೆ ಬದಲಾವಣೆಯೊಂದಿಗೆ."],
    [/^- a CNN \(MobileNetV2\).*$/, () => "- PlantVillage ದತ್ತಾಂಶದಲ್ಲಿ ತರಬೇತಿ ಪಡೆದ CNN (MobileNetV2) ಎಲೆಯ ಫೋಟೋ ಓದಿ ರೋಗ ಸೂಚಿಸುತ್ತದೆ."],
    [/^- a Random Forest model suggests crops.*$/, () => "- Random Forest ಮಾದರಿ ಮಣ್ಣಿನ ಪೋಷಕಾಂಶ, pH, ಮಳೆ, ತಾಪಮಾನ ಮತ್ತು ಆರ್ದ್ರತೆಯ ಆಧಾರದ ಮೇಲೆ ಬೆಳೆ ಸೂಚಿಸುತ್ತದೆ."],
    [/^- Random Forest, ([\d.]+)% hold-out accuracy, trained on (.+)\.$/, (t, a, s) => `- Random Forest, ${a}% ಪರೀಕ್ಷಾ ನಿಖರತೆ, ತರಬೇತಿ ದತ್ತಾಂಶ: ${/^Synthetic data/.test(s) ? "ಸಾಮಾನ್ಯ ಬೆಳೆ ಬೆಳವಣಿಗೆ ವ್ಯಾಪ್ತಿಗಳಿಂದ ರಚಿಸಿದ ಕೃತಕ ದತ್ತಾಂಶ" : s}.`],
    [/^- CNN model loaded \((\d+) classes\)\.$/, (t, n) => `- CNN ಮಾದರಿ ಲೋಡ್ ಆಗಿದೆ (${n} ವರ್ಗಗಳು).`],
    [/^- (.*)$/, (t, r) => { const x = t(r); return x === r ? null : "- " + x; }],
    [/^built from typical crop growing ranges \((\d+) crops, hold-out accuracy ([\d.]+)%\)\. Add the Kaggle$/, (t, c, a) => `ಸಾಮಾನ್ಯ ಬೆಳೆ ಬೆಳವಣಿಗೆ ವ್ಯಾಪ್ತಿಗಳಿಂದ ರಚಿಸಲಾಗಿದೆ (${c} ಬೆಳೆಗಳು, ಪರೀಕ್ಷಾ ನಿಖರತೆ ${a}%). Kaggle ನ`],
    [/^No prices for (.+) were found in the latest Agmarknet update\.$/, (t, s) => `ಇತ್ತೀಚಿನ Agmarknet ನವೀಕರಣದಲ್ಲಿ ${t(s)} ಗೆ ಬೆಲೆಗಳು ಸಿಗಲಿಲ್ಲ.`],
    [/^Optional\.$/, () => "ಐಚ್ಛಿಕ."],
    // disease
    [/^AI model loaded: (\d+) plant disease classes(?:, ([\d.]+)% accuracy on held-out PlantVillage photos)?\. It only knows the crops it was trained on, so it can be wrong for other plants\.$/,
      (t, n, a) => `AI ಮಾದರಿ ಲೋಡ್ ಆಗಿದೆ: ${n} ಸಸ್ಯ ರೋಗ ವರ್ಗಗಳು${a ? `, ಪರೀಕ್ಷಾ PlantVillage ಫೋಟೋಗಳಲ್ಲಿ ${a}% ನಿಖರತೆ` : ""}. ಇದು ತರಬೇತಿ ಪಡೆದ ಬೆಳೆಗಳನ್ನು ಮಾತ್ರ ಅರಿತಿದೆ, ಇತರ ಸಸ್ಯಗಳಿಗೆ ತಪ್ಪಾಗಬಹುದು.`],
    [/^The model is not confident enough \((\d+)%\) to give a reliable diagnosis\. (.*)$/, (t, p, rest) => `ವಿಶ್ವಾಸಾರ್ಹ ರೋಗನಿರ್ಣಯ ನೀಡಲು ಮಾದರಿಗೆ ಸಾಕಷ್ಟು ವಿಶ್ವಾಸವಿಲ್ಲ (${p}%). ${t(rest)}`],
    [/^Other possibilities: (.+)$/, (t, r) => "ಇತರ ಸಾಧ್ಯತೆಗಳು: " + r.split(/\), (?=[^)]+ \()/).map((x, i, a) => { const y = i < a.length - 1 ? x + ")" : x; return t(y); }).join(", ")],
    [/^(.+?) \(([\d.]+)%\)$/, (t, l, p) => { const x = diseaseLabel(l); return x ? `${x} (${p}%)` : null; }],
    [/^(.+ - .+)$/, (t, l) => diseaseLabel(l)],
    // crop recommendation
    [/^Model: Random Forest trained on (.+) \((\d+) crops, hold-out accuracy ([\d.]+)%\)\.$/, (t, s, c, a) => `ಮಾದರಿ: Random Forest, ತರಬೇತಿ ದತ್ತಾಂಶ ${s} (${c} ಬೆಳೆಗಳು, ಪರೀಕ್ಷಾ ನಿಖರತೆ ${a}%).`],
    [/^([\d.]+)% model confidence - (.*)$/, (t, p, r) => `ಮಾದರಿ ವಿಶ್ವಾಸ ${p}% - ${t(r)}`],
    [/^(\d+) of (\d+) conditions are in the ideal range for (.+)\.$/, (t, k, n, c) => `${crop(c)} ಬೆಳೆಗೆ ${n} ರಲ್ಲಿ ${k} ಪರಿಸ್ಥಿತಿಗಳು ಸೂಕ್ತ ವ್ಯಾಪ್ತಿಯಲ್ಲಿವೆ.`],
    [/^(.+?) \((-?[\d.]+)(?: ([^)]+))?\) is in the ideal range for (.+) \((-?[\d.]+) to (-?[\d.]+)\)\.$/, (t, l, v, u, c, lo, hi) => `${crop(c)} ಬೆಳೆಗೆ ${lab(l)} (${v}${sp(u)}) ಸೂಕ್ತ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ (${lo} ರಿಂದ ${hi}).`],
    [/^(.+?) is (low|high) for (.+): you entered (-?[\d.]+), ideal is (-?[\d.]+) to (-?[\d.]+)\.$/, (t, l, s, c, v, lo, hi) => `${crop(c)} ಬೆಳೆಗೆ ${lab(l)} ${s === "low" ? "ಕಡಿಮೆ" : "ಹೆಚ್ಚು"} ಇದೆ: ನೀವು ${v} ನಮೂದಿಸಿದ್ದೀರಿ, ಸೂಕ್ತ ಮೌಲ್ಯ ${lo} ರಿಂದ ${hi}.`],
    [/^(.+?) is also traditionally grown on (.+) soil, which supports this choice\.$/, (t, c, s) => `${crop(c)} ಅನ್ನು ಸಾಂಪ್ರದಾಯಿಕವಾಗಿ ${soil(s)} ಮಣ್ಣಿನಲ್ಲಿ ಬೆಳೆಯಲಾಗುತ್ತದೆ, ಇದು ಈ ಆಯ್ಕೆಯನ್ನು ಬೆಂಬಲಿಸುತ್ತದೆ.`],
    [/^(.+?) is not typically associated with (.+) soil\. Check drainage and local advice\.$/, (t, c, s) => `${crop(c)} ಸಾಮಾನ್ಯವಾಗಿ ${soil(s)} ಮಣ್ಣಿನೊಂದಿಗೆ ಸಂಬಂಧ ಹೊಂದಿಲ್ಲ. ನೀರು ಹೊರಹೋಗುವ ವ್ಯವಸ್ಥೆ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಸ್ಥಳೀಯ ಸಲಹೆ ಪಡೆಯಿರಿ.`],
    [/^Suitable conditions for (.+)$/, (t, c) => `${crop(c)} ಬೆಳೆಗೆ ಸೂಕ್ತ ಪರಿಸ್ಥಿತಿಗಳು`],
    [/^(.+) is required\.$/, (t, l) => LABEL[l] ? `${lab(l)} ಅಗತ್ಯವಿದೆ.` : null],
    [/^(.+) must be a number\.$/, (t, l) => LABEL[l] ? `${lab(l)} ಒಂದು ಸಂಖ್ಯೆಯಾಗಿರಬೇಕು.` : null],
    [/^(.+) should be between (-?[\d.]+) and (-?[\d.]+)\.$/, (t, l, a, b) => LABEL[l] ? `${lab(l)} ${a} ಮತ್ತು ${b} ರ ನಡುವೆ ಇರಬೇಕು.` : null],
    [/^Temperature and humidity filled from (.+?)( \(SAMPLE weather - no API key\))?\. Please enter rainfall yourself\.$/, (t, n, s) => `ತಾಪಮಾನ ಮತ್ತು ಆರ್ದ್ರತೆಯನ್ನು ${n} ನಿಂದ ತುಂಬಿಸಲಾಗಿದೆ${s ? " (ಮಾದರಿ ಹವಾಮಾನ - API ಕೀ ಇಲ್ಲ)" : ""}. ದಯವಿಟ್ಟು ಮಳೆಯನ್ನು ನೀವೇ ನಮೂದಿಸಿ.`],
    // single crop / disease names, e.g. result heading and chips
    [/^(.+?) ([\d.]+)%$/, (t, c, p) => ci(c) ? `${ci(c)} ${p}%` : null],
    [/^([A-Za-z ,()]+)$/, (t, s) => ci(s) || DIS[s.toLowerCase()] || null]
  ];

  window.SFA_KN = { exact, patterns, subs, crop, months: ["ಜನ", "ಫೆಬ್ರ", "ಮಾರ್ಚ್", "ಏಪ್ರಿ", "ಮೇ", "ಜೂನ್", "ಜುಲೈ", "ಆಗ", "ಸೆಪ್ಟೆಂ", "ಅಕ್ಟೋ", "ನವೆಂ", "ಡಿಸೆಂ"] };
})();
