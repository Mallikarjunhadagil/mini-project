"""Fixed lists used by Farm Connect (categories, units, places, status labels)."""

CATEGORIES = {
    "Vegetables": "bi-basket2",
    "Fruits": "bi-apple",
    "Grains & Cereals": "bi-flower1",
    "Pulses": "bi-circle-half",
    "Oilseeds": "bi-droplet",
    "Spices": "bi-fire",
    "Dairy & Eggs": "bi-egg",
    "Other": "bi-box-seam",
}

# keywords that map a crop name to a category (used to match buyer requirements to listings)
CATEGORY_KEYWORDS = {
    "Vegetables": ["tomato", "onion", "potato", "brinjal", "chilli", "chili", "okra", "cabbage", "cauliflower", "carrot",
                   "beans", "capsicum", "cucumber", "gourd", "pumpkin", "spinach", "beetroot", "radish", "drumstick", "peas"],
    "Fruits": ["mango", "banana", "apple", "grape", "orange", "papaya", "pomegranate", "watermelon", "guava", "lemon", "coconut"],
    "Grains & Cereals": ["rice", "paddy", "wheat", "maize", "corn", "jowar", "sorghum", "ragi", "millet", "bajra"],
    "Pulses": ["tur", "toor", "dal", "gram", "chickpea", "lentil", "moong", "urad", "bengal"],
    "Oilseeds": ["groundnut", "sunflower", "soybean", "sesame", "mustard", "castor", "safflower"],
    "Spices": ["turmeric", "ginger", "garlic", "coriander", "cardamom", "pepper", "cumin"],
}

UNITS = {"kg": 1.0, "quintal": 100.0, "tonne": 1000.0}      # kg in one unit
GRADES = {"A": "Grade A - premium, uniform", "B": "Grade B - good, minor blemishes", "C": "Grade C - mixed / processing"}
BUSINESS_TYPES = ["Restaurant", "Hotel", "Supermarket", "Wholesaler", "Godown / Warehouse", "Caterer", "Food processor", "Other"]
DELIVERY_METHODS = {"pickup": "Buyer collects from the farm", "delivery": "Farmer delivers"}
REPORT_REASONS = ["Wrong or misleading information", "Suspicious or fake listing", "Price looks unfair",
                  "Product not as described", "Offensive content", "Other"]

# District / city centres (approximate latitude, longitude). Used for "distance" only, so the figure is the
# straight-line distance between place centres, not a road distance.
PLACES = {
    "Bengaluru Urban": (12.97, 77.59), "Bengaluru Rural": (13.29, 77.54), "Ramanagara": (12.72, 77.28),
    "Kolar": (13.14, 78.13), "Chikkaballapur": (13.43, 77.73), "Tumakuru": (13.34, 77.10),
    "Chitradurga": (14.23, 76.40), "Davanagere": (14.47, 75.92), "Shivamogga": (13.93, 75.57),
    "Mysuru": (12.30, 76.64), "Mandya": (12.52, 76.90), "Hassan": (13.00, 76.10),
    "Chamarajanagar": (11.93, 76.94), "Kodagu": (12.42, 75.74), "Dakshina Kannada": (12.91, 74.86),
    "Udupi": (13.34, 74.75), "Uttara Kannada": (14.80, 74.13), "Chikkamagaluru": (13.32, 75.77),
    "Belagavi": (15.85, 74.50), "Bagalkote": (16.18, 75.70), "Vijayapura": (16.83, 75.71),
    "Dharwad": (15.46, 75.01), "Gadag": (15.43, 75.63), "Haveri": (14.79, 75.40),
    "Ballari": (15.14, 76.92), "Vijayanagara": (15.27, 76.39), "Koppal": (15.35, 76.15),
    "Raichur": (16.21, 77.36), "Yadgir": (16.77, 77.14), "Kalaburagi": (17.33, 76.83), "Bidar": (17.91, 77.52),
    "Hyderabad": (17.39, 78.49), "Chennai": (13.08, 80.27), "Coimbatore": (11.02, 76.96), "Kochi": (9.93, 76.27),
    "Mumbai": (19.08, 72.88), "Pune": (18.52, 73.86), "Nashik": (20.00, 73.79), "Delhi": (28.61, 77.21),
}

REQUEST_BADGES = {   # status -> (label, bootstrap-ish colour class)
    "pending": ("Awaiting farmer", "warn"), "countered": ("Counter-offer", "info"), "accepted": ("Accepted", "ok"),
    "rejected": ("Rejected", "bad"), "withdrawn": ("Withdrawn", "muted"), "confirmed": ("Order created", "ok"),
}
ORDER_BADGES = {
    "confirmed": ("Confirmed", "info"), "arranged": ("Delivery arranged", "teal"),
    "packed": ("Packed", "teal"), "out": ("Out for delivery / ready", "teal"),
    "completed": ("Completed", "ok"), "cancelled": ("Cancelled", "muted"),
}
PRODUCT_BADGES = {"active": ("Active", "ok"), "paused": ("Paused", "warn"), "soldout": ("Sold out", "muted")}
