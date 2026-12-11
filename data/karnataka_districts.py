"""Karnataka districts: dominant soil, rainfall class and the crops usually grown most (most common first).

Hand-written from general knowledge of Karnataka agriculture, NOT live statistics. To use real figures, put a CSV at
data/district_crops.csv with columns State,District,Crop,Area (hectares) and the app will rank crops by area instead.
"""
R_LOW, R_MED, R_HIGH, R_VHIGH = "low", "medium", "high", "very high"
RANK = {R_LOW: 0, R_MED: 1, R_HIGH: 2, R_VHIGH: 3}

DISTRICTS = {
    "Kalaburagi": ("Black (Regur)", R_LOW, ["toor", "jowar", "bengal_gram", "cotton", "sunflower"]),
    "Bidar": ("Black (Regur)", R_MED, ["soybean", "toor", "sugarcane", "jowar", "bengal_gram"]),
    "Yadgir": ("Black (Regur)", R_LOW, ["cotton", "toor", "paddy", "jowar", "bengal_gram"]),
    "Raichur": ("Black (Regur)", R_LOW, ["paddy", "cotton", "toor", "sunflower", "jowar"]),
    "Koppal": ("Red", R_LOW, ["paddy", "jowar", "maize", "groundnut", "bajra"]),
    "Ballari": ("Black (Regur)", R_LOW, ["cotton", "paddy", "jowar", "chilli", "maize"]),
    "Vijayanagara": ("Black (Regur)", R_LOW, ["paddy", "maize", "cotton", "sunflower", "jowar"]),
    "Vijayapura": ("Black (Regur)", R_LOW, ["jowar", "bengal_gram", "sugarcane", "grapes", "toor"]),
    "Bagalkot": ("Black (Regur)", R_LOW, ["sugarcane", "jowar", "maize", "bengal_gram", "groundnut"]),
    "Belagavi": ("Black (Regur)", R_MED, ["sugarcane", "maize", "soybean", "groundnut", "jowar"]),
    "Dharwad": ("Black (Regur)", R_MED, ["cotton", "soybean", "maize", "jowar", "groundnut"]),
    "Gadag": ("Black (Regur)", R_LOW, ["jowar", "onion", "sunflower", "bengal_gram", "cotton"]),
    "Haveri": ("Black (Regur)", R_MED, ["maize", "cotton", "chilli", "jowar", "groundnut"]),
    "Uttara Kannada": ("Laterite", R_VHIGH, ["paddy", "areca", "coconut", "sugarcane"]),
    "Shivamogga": ("Laterite", R_HIGH, ["paddy", "areca", "maize", "sugarcane"]),
    "Davanagere": ("Red", R_LOW, ["maize", "paddy", "areca", "cotton", "sunflower"]),
    "Chitradurga": ("Red", R_LOW, ["maize", "groundnut", "onion", "ragi", "sunflower"]),
    "Tumakuru": ("Red", R_LOW, ["ragi", "coconut", "groundnut", "areca", "maize"]),
    "Chikkaballapura": ("Red", R_LOW, ["ragi", "tomato", "grapes", "mulberry", "potato"]),
    "Kolar": ("Red", R_LOW, ["ragi", "tomato", "mango", "mulberry", "potato"]),
    "Bengaluru Urban": ("Red", R_MED, ["ragi", "tomato", "grapes", "mulberry"]),
    "Bengaluru Rural": ("Red", R_MED, ["ragi", "tomato", "grapes", "mulberry"]),
    "Ramanagara": ("Red", R_MED, ["ragi", "mango", "coconut", "mulberry"]),
    "Mandya": ("Red", R_MED, ["sugarcane", "paddy", "ragi", "coconut"]),
    "Mysuru": ("Red", R_MED, ["paddy", "ragi", "maize", "sugarcane", "cotton"]),
    "Chamarajanagar": ("Red", R_MED, ["maize", "sugarcane", "ragi", "cotton", "turmeric"]),
    "Hassan": ("Red", R_HIGH, ["coconut", "ragi", "potato", "coffee", "areca"]),
    "Chikkamagaluru": ("Laterite", R_VHIGH, ["coffee", "areca", "paddy"]),
    "Kodagu": ("Laterite", R_VHIGH, ["coffee", "paddy"]),
    "Dakshina Kannada": ("Laterite", R_VHIGH, ["paddy", "coconut", "areca"]),
    "Udupi": ("Laterite", R_VHIGH, ["paddy", "coconut", "areca"]),
}
ALIASES = {
    "gulbarga": "Kalaburagi", "bijapur": "Vijayapura", "bellary": "Ballari", "belgaum": "Belagavi", "shimoga": "Shivamogga",
    "tumkur": "Tumakuru", "mysore": "Mysuru", "chikmagalur": "Chikkamagaluru", "davangere": "Davanagere", "chikballapur": "Chikkaballapura",
    "chikkaballapur": "Chikkaballapura", "bangalore urban": "Bengaluru Urban", "bangalore rural": "Bengaluru Rural", "bangalore": "Bengaluru Urban",
    "bengaluru": "Bengaluru Urban", "bangalore south": "Bengaluru Urban", "ramanagar": "Ramanagara", "chamrajnagar": "Chamarajanagar",
    "uttar kannada": "Uttara Kannada", "north canara": "Uttara Kannada", "south canara": "Dakshina Kannada", "mangalore": "Dakshina Kannada",
    "coorg": "Kodagu", "yadagiri": "Yadgir", "vijayanagar": "Vijayanagara", "hospet": "Vijayanagara",
}
