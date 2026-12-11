"""Crop profiles used by the location-based recommendation.

These are general agronomy guidelines (typical for South / Central India), written by hand - they are NOT measured
data. water: 1 = fine on rain alone, 2 = needs some irrigation in dry spells, 3 = needs assured irrigation.
rain_min: lowest district rainfall class the crop is normally grown in without special arrangements.
"""
SOIL_BLACK, SOIL_RED, SOIL_ALL = "Black (Regur)", "Red", "Loamy"

# key: (label, sowing months, water need, soils it likes, minimum rainfall class, season text, model crop key or None, tip)
PROFILES = {
    "toor": ("Toor dal (pigeon pea)", [6, 7], 1, {"Black (Regur)", "Red", "Loamy"}, "low", "Kharif, sow Jun-Jul", "pigeonpeas", "Grows on rain alone; intercrop with jowar or cotton."),
    "jowar": ("Jowar (sorghum)", [6, 7, 9, 10], 1, {"Black (Regur)", "Red", "Loamy"}, "low", "Kharif (Jun-Jul) or Rabi (Sep-Oct)", None, "Hardy; good for dry areas and fodder."),
    "bajra": ("Bajra (pearl millet)", [6, 7], 1, {"Sandy", "Red", "Black (Regur)"}, "low", "Kharif, sow Jun-Jul", None, "Very drought tolerant."),
    "ragi": ("Ragi (finger millet)", [6, 7, 8], 1, {"Red", "Laterite", "Loamy"}, "low", "Kharif, sow Jun-Aug", None, "Best on red soils with moderate rain."),
    "maize": ("Maize", [6, 7, 10, 11, 2], 2, {"Loamy", "Red", "Black (Regur)", "Alluvial"}, "low", "Kharif / Rabi / Summer", "maize", "Responds well to irrigation and fertiliser."),
    "paddy": ("Paddy (rice)", [6, 7, 11, 12], 3, {"Clay", "Alluvial", "Laterite", "Loamy"}, "medium", "Kharif (Jun-Jul), Rabi (Nov-Dec)", "rice", "Needs plenty of water; avoid on borewell alone in dry areas."),
    "wheat": ("Wheat", [11], 2, {"Black (Regur)", "Alluvial", "Loamy"}, "low", "Rabi, sow in November", None, "Needs 3-4 irrigations."),
    "bengal_gram": ("Bengal gram (chickpea)", [10, 11], 1, {"Black (Regur)", "Loamy"}, "low", "Rabi, sow Oct-Nov", "chickpea", "Good dry-land rabi pulse on black soil."),
    "green_gram": ("Green gram (moong)", [6, 7, 2, 3], 1, {"Red", "Loamy", "Black (Regur)"}, "low", "Kharif or Summer", "mungbean", "Short duration (about 65 days)."),
    "black_gram": ("Black gram (urad)", [6, 7, 9, 10], 1, {"Black (Regur)", "Loamy", "Red"}, "low", "Kharif or Rabi", "blackgram", "Short duration pulse; improves soil."),
    "horse_gram": ("Horse gram", [9, 10], 1, {"Red", "Laterite"}, "low", "Late Kharif / Rabi", None, "Grows on poor, dry soils."),
    "groundnut": ("Groundnut", [6, 7, 11, 1], 2, {"Sandy", "Red", "Loamy"}, "low", "Kharif or Rabi/Summer", None, "Likes light, well-drained soil."),
    "sunflower": ("Sunflower", [6, 7, 10, 11, 1], 1, {"Black (Regur)", "Red", "Loamy"}, "low", "Kharif or Rabi", None, "Flexible sowing time; moderate water."),
    "soybean": ("Soybean", [6, 7], 2, {"Black (Regur)", "Loamy"}, "medium", "Kharif, sow Jun-Jul", None, "Needs good rain at pod filling."),
    "safflower": ("Safflower", [9, 10], 1, {"Black (Regur)"}, "low", "Rabi, sow Sep-Oct", None, "Drought hardy oilseed on black soil."),
    "cotton": ("Cotton", [6, 7], 2, {"Black (Regur)", "Red"}, "low", "Kharif, sow Jun-Jul", "cotton", "Black soil; watch for bollworm."),
    "sugarcane": ("Sugarcane", [1, 2, 3, 10, 11], 3, {"Black (Regur)", "Alluvial", "Loamy"}, "low", "Plant Oct-Mar", None, "Needs assured irrigation for 12 months."),
    "onion": ("Onion", [6, 7, 10, 11], 2, {"Loamy", "Red", "Black (Regur)"}, "low", "Kharif or Rabi", None, "Price swings a lot; plan storage."),
    "tomato": ("Tomato", [6, 7, 10, 11, 1], 2, {"Loamy", "Red"}, "low", "Round the year", None, "Needs staking and regular pest checks."),
    "chilli": ("Chilli", [6, 7, 8], 2, {"Black (Regur)", "Red", "Loamy"}, "low", "Kharif, transplant Jun-Aug", None, "Sensitive to waterlogging."),
    "turmeric": ("Turmeric", [5, 6], 3, {"Red", "Loamy", "Alluvial"}, "medium", "Plant May-Jun", None, "9-month crop needing steady moisture."),
    "potato": ("Potato", [10, 11, 6], 2, {"Loamy", "Red"}, "medium", "Rabi / hill Kharif", None, "Cool weather crop."),
    "banana": ("Banana", [6, 7, 8, 2, 3], 3, {"Alluvial", "Loamy", "Laterite", "Clay"}, "medium", "Plant Jun-Aug or Feb-Mar", "banana", "Needs steady water; drip works best."),
    "mango": ("Mango", [7, 8], 1, {"Red", "Laterite", "Loamy", "Alluvial"}, "low", "Plant Jul-Aug", "mango", "Needs water only while young."),
    "pomegranate": ("Pomegranate", [7, 8, 2, 3], 1, {"Black (Regur)", "Red", "Sandy"}, "low", "Plant Jul-Aug or Feb-Mar", "pomegranate", "Drought tolerant; drip recommended."),
    "grapes": ("Grapes", [10, 11, 12], 2, {"Black (Regur)", "Red", "Sandy"}, "low", "Pruning cycles Oct-Mar", "grapes", "Needs drip and trellis; high investment."),
    "papaya": ("Papaya", [6, 7, 10, 11], 2, {"Loamy", "Red", "Sandy"}, "low", "Plant Jun-Jul or Oct-Nov", "papaya", "Avoid waterlogging."),
    "coconut": ("Coconut", [6, 7, 8], 3, {"Laterite", "Sandy", "Loamy", "Red"}, "medium", "Plant Jun-Aug", "coconut", "Needs water in summer."),
    "areca": ("Areca nut", [6, 7, 8], 3, {"Laterite", "Loamy", "Red"}, "high", "Plant Jun-Aug", None, "Humid, high-rain areas."),
    "coffee": ("Coffee", [6, 7], 2, {"Red", "Laterite", "Loamy"}, "high", "Plant Jun-Jul under shade", "coffee", "Hill areas with good rain only."),
    "mulberry": ("Mulberry (silk worm rearing)", [6, 7, 10, 11], 2, {"Red", "Loamy"}, "low", "Plant Jun-Jul or Oct-Nov", None, "Steady income with irrigation."),
}
