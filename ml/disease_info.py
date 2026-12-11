"""Symptoms, treatment and prevention notes for PlantVillage disease classes.

General guidance only - always confirm with a local agriculture officer / KVK before
spraying, and follow the label dose of any product.
"""

# (keywords that must all appear in the lower-cased disease name, info)
_ENTRIES = [
    (["healthy"], {
        "symptoms": "Leaves look green and uniform with no spots, mould or curling.",
        "treatment": ["No treatment needed."],
        "prevention": ["Keep scouting every week.", "Water at the base of the plant, not on the leaves.",
                       "Use balanced fertilizer and remove weeds."],
    }),
    (["scab"], {
        "symptoms": "Olive-green to dark scabby spots on leaves and fruit; leaves may curl and fall early.",
        "treatment": ["Remove and destroy badly infected leaves and fruit.",
                      "Spray a recommended fungicide (for example mancozeb or captan) at the labelled dose."],
        "prevention": ["Rake and destroy fallen leaves in autumn.", "Prune for open canopy and good airflow.",
                       "Choose scab-resistant varieties."],
    }),
    (["black rot"], {
        "symptoms": "Brown circular leaf spots with dark edges; fruit turns black, shrivels and stays on the plant.",
        "treatment": ["Cut out cankers and remove mummified fruit.", "Apply a protectant fungicide as advised locally."],
        "prevention": ["Remove infected fruit and prunings from the field.", "Improve air circulation.",
                       "Avoid overhead irrigation."],
    }),
    (["cedar apple rust"], {
        "symptoms": "Bright yellow-orange spots on the upper leaf surface, sometimes with tube-like growths underneath.",
        "treatment": ["Apply a recommended fungicide from pink bud stage.", "Remove nearby juniper / cedar hosts if possible."],
        "prevention": ["Plant resistant varieties.", "Keep apples away from juniper trees."],
    }),
    (["powdery mildew"], {
        "symptoms": "White powdery coating on leaves and shoots; leaves may curl, twist or turn yellow.",
        "treatment": ["Spray wettable sulphur or a recommended fungicide.", "Remove heavily infected leaves."],
        "prevention": ["Give plants space for airflow.", "Avoid excess nitrogen.", "Water in the morning."],
    }),
    (["cercospora"], {
        "symptoms": "Long rectangular grey to tan spots between the leaf veins, mostly on lower leaves first.",
        "treatment": ["Apply a recommended fungicide if spots reach the upper leaves.", "Remove severely affected plants."],
        "prevention": ["Rotate crops (avoid maize after maize).", "Plough crop residue under after harvest.",
                       "Plant resistant hybrids."],
    }),
    (["common rust"], {
        "symptoms": "Small reddish-brown powdery pustules on both sides of the leaf.",
        "treatment": ["Apply a recommended fungicide when pustules appear early.", "Monitor neighbouring fields."],
        "prevention": ["Plant resistant hybrids.", "Sow early so the crop matures before rust peaks."],
    }),
    (["northern leaf blight"], {
        "symptoms": "Long cigar-shaped grey-green or tan lesions on leaves that join together in severe cases.",
        "treatment": ["Apply a recommended fungicide at early lesion stage."],
        "prevention": ["Use resistant hybrids.", "Rotate crops and manage residue.", "Avoid dense planting."],
    }),
    (["esca"], {
        "symptoms": "Tiger-stripe yellow or red patches between leaf veins, and dark spots on berries.",
        "treatment": ["Prune out affected wood and burn it.", "Protect pruning wounds with a wound sealant."],
        "prevention": ["Prune in dry weather.", "Disinfect pruning tools.", "Avoid large pruning wounds."],
    }),
    (["leaf blight"], {
        "symptoms": "Irregular brown to dark spots on leaves that may merge and cause early leaf drop.",
        "treatment": ["Spray a recommended copper-based or systemic fungicide.", "Remove infected leaves."],
        "prevention": ["Improve canopy airflow.", "Avoid wetting the leaves when irrigating.", "Clean up fallen leaves."],
    }),
    (["haunglongbing"], {
        "symptoms": "Yellow blotchy mottling of leaves, small lopsided green fruit, and twig dieback.",
        "treatment": ["There is no cure: remove and destroy infected trees.", "Control the psyllid insect vector."],
        "prevention": ["Plant disease-free certified saplings.", "Monitor and control citrus psyllids.",
                       "Report suspected cases to the local agriculture department."],
    }),
    (["bacterial spot"], {
        "symptoms": "Small dark water-soaked spots on leaves and fruit that turn brown with a yellow halo.",
        "treatment": ["Spray copper-based bactericide as advised.", "Remove badly infected leaves."],
        "prevention": ["Use disease-free seed and seedlings.", "Avoid working in wet fields.",
                       "Rotate crops and avoid overhead irrigation."],
    }),
    (["early blight"], {
        "symptoms": "Brown spots with concentric rings (target pattern) on older leaves, often with yellowing around them.",
        "treatment": ["Remove affected lower leaves.", "Apply mancozeb or chlorothalonil as per label."],
        "prevention": ["Rotate crops for 2 to 3 years.", "Mulch to stop soil splash.", "Keep plants well fed and watered."],
    }),
    (["late blight"], {
        "symptoms": "Large dark water-soaked patches on leaves, white mould on the underside in humid weather, and rotting tubers or fruit.",
        "treatment": ["Act immediately: remove and destroy infected plants.",
                      "Spray a recommended fungicide (for example metalaxyl + mancozeb) and repeat as advised."],
        "prevention": ["Use certified disease-free seed potatoes or seedlings.", "Avoid overhead watering and dense planting.",
                       "Spray protectively before long wet spells."],
    }),
    (["leaf scorch"], {
        "symptoms": "Many small purple spots that enlarge and give leaves a scorched, burnt look.",
        "treatment": ["Remove infected leaves.", "Apply a recommended fungicide."],
        "prevention": ["Use resistant varieties.", "Avoid overhead watering.", "Renovate beds after harvest."],
    }),
    (["leaf mold"], {
        "symptoms": "Pale yellow patches on top of leaves with olive-green velvety mould underneath.",
        "treatment": ["Improve ventilation immediately.", "Apply a recommended fungicide and remove infected leaves."],
        "prevention": ["Reduce humidity in greenhouses.", "Space plants and prune lower leaves.", "Use resistant varieties."],
    }),
    (["septoria"], {
        "symptoms": "Many small circular spots with dark borders and grey centres, starting on lower leaves.",
        "treatment": ["Remove infected lower leaves.", "Spray chlorothalonil or a recommended fungicide."],
        "prevention": ["Rotate crops.", "Mulch around plants.", "Avoid wetting the foliage."],
    }),
    (["spider mite"], {
        "symptoms": "Tiny yellow speckles on leaves, fine webbing underneath, and bronzed, dry-looking leaves.",
        "treatment": ["Spray neem oil or an acaricide recommended for your crop.", "Wash plants with a strong water jet."],
        "prevention": ["Avoid dusty, water-stressed conditions.", "Encourage natural predators.", "Check leaf undersides regularly."],
    }),
    (["target spot"], {
        "symptoms": "Brown spots with concentric rings on leaves, stems and fruit.",
        "treatment": ["Remove affected leaves.", "Apply a recommended fungicide."],
        "prevention": ["Improve airflow with staking and pruning.", "Rotate crops.", "Avoid overhead irrigation."],
    }),
    (["yellow leaf curl"], {
        "symptoms": "Leaves curl upward and turn yellow at the edges, plants stay stunted with few fruits.",
        "treatment": ["There is no cure: remove infected plants.", "Control whiteflies with neem oil or recommended insecticide."],
        "prevention": ["Use virus-resistant varieties.", "Use yellow sticky traps and insect nets in nurseries.",
                       "Remove weeds that host whiteflies."],
    }),
    (["mosaic virus"], {
        "symptoms": "Mottled light and dark green leaf pattern, distorted or fern-like leaves and stunted growth.",
        "treatment": ["There is no cure: remove and destroy infected plants.", "Disinfect tools and wash hands after handling."],
        "prevention": ["Use certified virus-free seed.", "Control aphids and other insect vectors.", "Do not use tobacco near plants."],
    }),
]

GENERIC = {
    "symptoms": "No detailed notes are stored for this disease.",
    "treatment": ["Contact your local Krishi Vigyan Kendra (KVK) or agriculture officer with this photo."],
    "prevention": ["Remove infected leaves.", "Avoid overhead watering.", "Rotate crops and keep the field clean."],
}


def split_class_name(class_name):
    """'Tomato___Late_blight' -> ('Tomato', 'Late blight')."""
    crop, _, disease = class_name.partition("___")
    clean = lambda s: s.replace("_", " ").replace("  ", " ").strip(" ,")  # noqa: E731
    return clean(crop), clean(disease)


def lookup(class_name):
    crop, disease = split_class_name(class_name)
    name = disease.lower()
    for keywords, info in _ENTRIES:
        if all(k in name for k in keywords):
            return crop, disease, info
    return crop, disease, GENERIC
