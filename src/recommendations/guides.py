"""Crop guide, fertilizer guide and soil analysis content.

Values are expressed as general agronomic ranges drawn from common extension
guidance. Where a precise figure cannot be stated reliably the field is left as
"Information not available" rather than inventing a number. All guidance is
educational and does not replace local soil testing or extension advice.
"""
from __future__ import annotations

from typing import Any

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
]

SEASONS = ["Kharif", "Rabi", "Zaid"]

SOIL_TYPES = [
    "Loamy soil", "Sandy loam soil", "Sandy soil", "Black soil",
    "Alluvial soil", "Clayey soil",
]

CROP_CATEGORIES = ["Cereal", "Pulse", "Fruit", "Fibre", "Plantation", "Vegetable / Other"]

# --------------------------------------------------------------------------
# Soil quality analysis (used on the prediction page and in reports)
# --------------------------------------------------------------------------
def analyze_soil_quality(nitrogen: float, phosphorus: float, potassium: float, ph: float) -> dict:
    def status(value: float) -> str:
        if value < 20:
            return "Low"
        if value > 80:
            return "High"
        return "Balanced"

    nutrients = {
        "Nitrogen": (nitrogen, status(nitrogen)),
        "Phosphorus": (phosphorus, status(phosphorus)),
        "Potassium": (potassium, status(potassium)),
    }
    ph_status = "Acidic" if ph < 5.5 else "Alkaline" if ph > 8.5 else "Suitable"

    balanced = sum(1 for _, s in nutrients.values() if s == "Balanced") + (ph_status == "Suitable")
    quality = (
        "Excellent" if balanced >= 4
        else "Good" if balanced >= 3
        else "Moderate" if balanced >= 2
        else "Needs attention"
    )

    recommendations: list[str] = []
    for name, (_, s) in nutrients.items():
        if s == "Low":
            recommendations.append(f"{name} appears low; supplement with a suitable fertilizer or organic matter.")
        elif s == "High":
            recommendations.append(f"{name} appears high; monitor to avoid nutrient imbalance.")
    if ph_status == "Acidic":
        recommendations.append("Soil is acidic; agricultural lime can help raise pH.")
    elif ph_status == "Alkaline":
        recommendations.append("Soil is alkaline; organic matter or gypsum can help lower pH.")
    if not recommendations:
        recommendations.append("Nutrient balance looks healthy; maintain it with regular organic matter.")

    return {
        "quality": quality,
        "ph_status": ph_status,
        "nutrients": {name: s for name, (_, s) in nutrients.items()},
        "recommendations": recommendations,
    }


# --------------------------------------------------------------------------
# Crop guide
# --------------------------------------------------------------------------
_UNAVAILABLE = "Information not available from a reliable source."

CROP_GUIDE: dict[str, dict[str, Any]] = {
    "rice": {
        "emoji": "🌾", "category": "Cereal",
        "description": "A staple cereal grown in flooded or continuously moist fields, especially in monsoon-fed regions.",
        "soil": "Clayey and alluvial soils that hold water well.",
        "temperature": "Warm conditions, roughly 20-35 °C.",
        "water": "High water requirement; fields are usually kept flooded or saturated.",
        "rainfall": "Favours high rainfall (often above 150 mm over the season).",
        "season": "Kharif (main), also Zaid in some areas.",
        "duration": "Typically 100-150 days depending on variety.",
        "guidance": "Prepare puddled fields, transplant healthy seedlings and keep water depth steady. Split nitrogen application across tillering and panicle stages.",
        "problems": "Blast, bacterial blight, stem borer and water stress during flowering.",
        "harvest": "Harvest when grains turn golden and moisture drops; drain the field before cutting.",
    },
    "maize": {
        "emoji": "🌽", "category": "Cereal",
        "description": "A versatile cereal used for food, feed and industrial products.",
        "soil": "Well-drained loamy and alluvial soils.",
        "temperature": "Warm conditions, roughly 18-30 °C.",
        "water": "Moderate; sensitive to waterlogging.",
        "rainfall": "Moderate rainfall (often 60-110 mm over the season).",
        "season": "Kharif and Rabi.",
        "duration": "Around 90-120 days.",
        "guidance": "Sow on well-prepared seedbeds, maintain plant spacing and top-dress nitrogen at knee-high and tasseling stages.",
        "problems": "Fall armyworm, stem borer, and moisture stress at tasseling.",
        "harvest": "Harvest cobs when husks dry and kernels harden.",
    },
    "chickpea": {
        "emoji": "🌱", "category": "Pulse",
        "description": "A cool-season pulse that fixes nitrogen and improves soil health.",
        "soil": "Well-drained loamy and black soils.",
        "temperature": "Cool conditions, roughly 15-25 °C.",
        "water": "Low; light irrigation at flowering and pod formation.",
        "rainfall": "Low to moderate rainfall.",
        "season": "Rabi.",
        "duration": "Around 95-120 days.",
        "guidance": "Inoculate seed with Rhizobium, use low nitrogen with adequate phosphorus, and avoid excess irrigation.",
        "problems": "Pod borer, wilt and root rot in poorly drained soils.",
        "harvest": "Harvest when pods turn brown and leaves begin to shed.",
    },
    "kidneybeans": {
        "emoji": "🫘", "category": "Pulse",
        "description": "A protein-rich pulse suited to moderate temperatures and managed moisture.",
        "soil": "Well-drained loamy soils.",
        "temperature": "Moderate, roughly 15-25 °C.",
        "water": "Moderate; avoid waterlogging.",
        "rainfall": "Moderate rainfall.",
        "season": "Rabi / Kharif depending on region.",
        "duration": "Around 90-120 days.",
        "guidance": "Use balanced nutrition with modest nitrogen, and irrigate at flowering and pod fill.",
        "problems": "Anthracnose, rust and root rot.",
        "harvest": "Harvest when pods mature and dry.",
    },
    "pigeonpeas": {
        "emoji": "🌿", "category": "Pulse",
        "description": "A hardy, deep-rooted pulse that tolerates a range of warm conditions.",
        "soil": "Well-drained alluvial, black and loamy soils.",
        "temperature": "Warm, roughly 18-38 °C.",
        "water": "Low to moderate; drought tolerant once established.",
        "rainfall": "Moderate rainfall.",
        "season": "Kharif.",
        "duration": "Around 150-200 days (long duration).",
        "guidance": "Sow with the onset of monsoon; control weeds early and protect against pod borers.",
        "problems": "Pod borer (Helicoverpa), wilt and sterility mosaic.",
        "harvest": "Harvest when pods dry and turn brown.",
    },
    "mothbeans": {
        "emoji": "🌱", "category": "Pulse",
        "description": "An extremely drought-tolerant pulse for arid and semi-arid regions.",
        "soil": "Light sandy and sandy loam soils.",
        "temperature": "Warm, roughly 24-32 °C.",
        "water": "Very low.",
        "rainfall": "Low rainfall.",
        "season": "Kharif.",
        "duration": "Around 70-90 days.",
        "guidance": "Sow on light soils after monsoon onset; minimal inputs are usually needed.",
        "problems": "Generally few pests; watch for aphids and leaf diseases.",
        "harvest": "Harvest when pods mature and dry.",
    },
    "mungbean": {
        "emoji": "🌱", "category": "Pulse",
        "description": "A short-duration green gram suited to warm weather and quick rotations.",
        "soil": "Well-drained loamy and sandy loam soils.",
        "temperature": "Warm, roughly 27-35 °C.",
        "water": "Low to moderate.",
        "rainfall": "Low to moderate rainfall.",
        "season": "Kharif and Zaid.",
        "duration": "Around 60-90 days.",
        "guidance": "Sow in warm months, keep the crop weed-free early, and avoid excess nitrogen.",
        "problems": "Yellow mosaic virus, powdery mildew and aphids.",
        "harvest": "Harvest when pods turn black and dry.",
    },
    "blackgram": {
        "emoji": "🌱", "category": "Pulse",
        "description": "A warm-season pulse with good protein content.",
        "soil": "Well-drained black, alluvial and loamy soils.",
        "temperature": "Warm, roughly 25-35 °C.",
        "water": "Low to moderate.",
        "rainfall": "Moderate rainfall.",
        "season": "Kharif and Zaid.",
        "duration": "Around 70-90 days.",
        "guidance": "Use modest nitrogen with adequate phosphorus and potassium; irrigate during flowering.",
        "problems": "Yellow mosaic, leaf crinkle and pod borers.",
        "harvest": "Harvest when pods mature and dry.",
    },
    "lentil": {
        "emoji": "🌱", "category": "Pulse",
        "description": "A cool-season pulse that enriches soil nitrogen.",
        "soil": "Loamy and alluvial soils.",
        "temperature": "Cool, roughly 18-29 °C.",
        "water": "Low; light irrigation at flowering and pod set.",
        "rainfall": "Low rainfall.",
        "season": "Rabi.",
        "duration": "Around 100-120 days.",
        "guidance": "Sow early in the Rabi season and avoid excess irrigation.",
        "problems": "Rust, wilt and aphids.",
        "harvest": "Harvest when plants yellow and pods dry.",
    },
    "pomegranate": {
        "emoji": "🍎", "category": "Fruit",
        "description": "A hardy fruit crop suited to warm, dry climates with controlled irrigation.",
        "soil": "Well-drained loamy and alluvial soils.",
        "temperature": "Warm, roughly 18-28 °C.",
        "water": "Moderate; sensitive to waterlogging.",
        "rainfall": "Low to moderate rainfall.",
        "season": "Perennial; flowering in late winter/spring.",
        "duration": "Fruits from around the third year.",
        "guidance": "Use drip irrigation, prune to shape the plant and apply potassium-rich nutrition.",
        "problems": "Bacterial blight, fruit borer and fruit cracking from uneven irrigation.",
        "harvest": "Harvest when fruit skin turns deep red and gives a metallic sound when tapped.",
    },
    "banana": {
        "emoji": "🍌", "category": "Fruit",
        "description": "A tropical fruit with high demand for moisture and potassium.",
        "soil": "Deep, well-drained alluvial and loamy soils.",
        "temperature": "Warm, roughly 25-33 °C.",
        "water": "High; consistent moisture required.",
        "rainfall": "Moderate to high rainfall.",
        "season": "Perennial in tropical climates.",
        "duration": "Harvest around 10-12 months after planting.",
        "guidance": "Plant healthy suckers, keep soil moist and apply potassium-rich nutrition.",
        "problems": "Panama wilt, sigatoka leaf spot and bunch feeding insects.",
        "harvest": "Harvest bunches when fingers are fully formed but before they ripen.",
    },
    "mango": {
        "emoji": "🥭", "category": "Fruit",
        "description": "A major tropical fruit tree requiring warm weather and a dry spell to flower.",
        "soil": "Deep, well-drained loamy and alluvial soils.",
        "temperature": "Warm, roughly 27-38 °C.",
        "water": "Moderate; reduce irrigation before flowering.",
        "rainfall": "Moderate rainfall with a dry flowering period.",
        "season": "Flowering in winter/spring; fruit in summer.",
        "duration": "Trees fruit from around the third to fifth year.",
        "guidance": "Prune for an open canopy and apply potassium-rich nutrition.",
        "problems": "Mango hopper, anthracnose and fruit fly.",
        "harvest": "Harvest mature green fruit for transport or ripe fruit for local markets.",
    },
    "grapes": {
        "emoji": "🍇", "category": "Fruit",
        "description": "A high-value fruit grown with trellising and precise irrigation.",
        "soil": "Well-drained loamy and sandy loam soils.",
        "temperature": "Favourable band roughly 10-40 °C depending on stage.",
        "water": "Controlled; drip irrigation recommended.",
        "rainfall": "Low rainfall preferred, especially near harvest.",
        "season": "Pruned cycles across winter/spring.",
        "duration": "First commercial crop around the second year.",
        "guidance": "Follow a pruning schedule, use drip irrigation and apply balanced nutrition with extra potassium before fruiting.",
        "problems": "Downy mildew, powdery mildew and berry shatter.",
        "harvest": "Harvest bunches when berries are fully coloured and sweet.",
    },
    "watermelon": {
        "emoji": "🍉", "category": "Vegetable / Other",
        "description": "A warm-season vine fruit with high water content and quick returns.",
        "soil": "Well-drained sandy and sandy loam soils.",
        "temperature": "Warm, roughly 25-38 °C.",
        "water": "Moderate; reduce before harvest to concentrate sweetness.",
        "rainfall": "Low rainfall preferred.",
        "season": "Zaid (summer).",
        "duration": "Around 80-100 days.",
        "guidance": "Sow on raised beds, keep the crop weed-free and irrigate steadily until fruit set.",
        "problems": "Fusarium wilt, powdery mildew and fruit fly.",
        "harvest": "Harvest when the skin dulls and the tendril nearest the fruit dries.",
    },
    "apple": {
        "emoji": "🍎", "category": "Fruit",
        "description": "A temperate fruit requiring cool winters and mild summers.",
        "soil": "Well-drained loamy soils.",
        "temperature": "Cool, roughly 10-21 °C; needs winter chilling.",
        "water": "Moderate; regular irrigation in dry periods.",
        "rainfall": "Moderate, well-distributed rainfall.",
        "season": "Temperate belt; harvest in late summer/autumn.",
        "duration": "First commercial crop after several years.",
        "guidance": "Plant certified nursery stock, prune annually and follow a spray schedule.",
        "problems": "Scab, powdery mildew and woolly aphids.",
        "harvest": "Harvest when fruit colours fully and separates easily from the spur.",
    },
    "orange": {
        "emoji": "🍊", "category": "Fruit",
        "description": "A subtropical citrus crop needing regular moisture and micronutrients.",
        "soil": "Well-drained loamy and alluvial soils.",
        "temperature": "Subtropical, roughly 15-35 °C.",
        "water": "Moderate; regular irrigation during dry spells.",
        "rainfall": "Moderate rainfall.",
        "season": "Fruits in winter across most regions.",
        "duration": "Trees fruit from around the fourth year.",
        "guidance": "Apply balanced nutrition with zinc and magnesium, and control weeds around the trunk.",
        "problems": "Citrus canker, greening and fruit sucking moths.",
        "harvest": "Harvest when fruit attains full colour and juice content.",
    },
    "papaya": {
        "emoji": "🧡", "category": "Fruit",
        "description": "A fast-growing tropical fruit that bears within the first year.",
        "soil": "Well-drained loamy and alluvial soils.",
        "temperature": "Warm, roughly 23-38 °C.",
        "water": "High; avoid waterlogging.",
        "rainfall": "Moderate to high rainfall.",
        "season": "Perennial in tropical climates.",
        "duration": "Fruiting begins around 9-12 months.",
        "guidance": "Plant on raised beds, maintain male/female ratio where needed and apply nitrogen-potassium nutrition.",
        "problems": "Papaya ring spot virus, powdery mildew, and root rot in wet soils.",
        "harvest": "Harvest when fruit shows a slight yellow tinge.",
    },
    "coconut": {
        "emoji": "🥥", "category": "Plantation",
        "description": "A tropical plantation crop with steady demand and long bearing life.",
        "soil": "Sandy, loamy and alluvial soils with good drainage.",
        "temperature": "Warm and humid, roughly 25-35 °C.",
        "water": "High; regular moisture with good drainage.",
        "rainfall": "Moderate to high rainfall.",
        "season": "Perennial; planting at the onset of monsoon.",
        "duration": "Bearing from around the fifth to seventh year.",
        "guidance": "Plant healthy seedlings in pits, apply potassium-rich nutrition and organic manure, and keep a basin for watering.",
        "problems": "Rhinoceros beetle, red palm weevil and bud rot in prolonged wet spells.",
        "harvest": "Harvest bunches at the right maturity for the intended product (tender nut or copra).",
    },
    "cotton": {
        "emoji": "☁️", "category": "Fibre",
        "description": "A major fibre crop suited to warm climates with good drainage.",
        "soil": "Black and alluvial soils.",
        "temperature": "Warm, roughly 22-35 °C.",
        "water": "Moderate; sensitive to waterlogging.",
        "rainfall": "Moderate rainfall.",
        "season": "Kharif.",
        "duration": "Around 150-200 days.",
        "guidance": "Sow on well-drained soils, apply balanced nutrition with extra potassium near flowering and manage pests through scouting.",
        "problems": "Bollworm complex, whitefly and sucking pests.",
        "harvest": "Pick bolls in multiple rounds as they open.",
    },
    "jute": {
        "emoji": "🌿", "category": "Fibre",
        "description": "A natural fibre crop grown in warm, humid conditions.",
        "soil": "Alluvial and clayey soils.",
        "temperature": "Warm, roughly 24-38 °C.",
        "water": "High; requires consistent moisture.",
        "rainfall": "High rainfall.",
        "season": "Kharif.",
        "duration": "Around 100-120 days.",
        "guidance": "Sow after monsoon onset, thin to proper spacing and apply nitrogen-rich nutrition.",
        "problems": "Stem rot, semilooper and weeds.",
        "harvest": "Harvest at the small-pod stage and ret the stems in water before fibre extraction.",
    },
    "coffee": {
        "emoji": "☕", "category": "Plantation",
        "description": "A plantation crop grown in shaded, humid highland conditions.",
        "soil": "Fertile, well-drained loamy and alluvial soils.",
        "temperature": "Mild, roughly 23-28 °C.",
        "water": "Moderate to high; consistent moisture with drainage.",
        "rainfall": "Moderate to high rainfall.",
        "season": "Perennial; planting at the onset of monsoon.",
        "duration": "Bearing from around the third year.",
        "guidance": "Provide shade, apply balanced nutrition with organic manure and prune regularly.",
        "problems": "Coffee berry borer, leaf rust and white stem borer.",
        "harvest": "Harvest ripe cherries selectively for good quality.",
    },
    "muskmelon": {
        "emoji": "🍈", "category": "Vegetable / Other",
        "description": "A warm-season vine fruit with a short cycle and good market value.",
        "soil": "Well-drained sandy and sandy loam soils.",
        "temperature": "Warm, roughly 27-33 °C.",
        "water": "Moderate; reduce before harvest to improve sweetness.",
        "rainfall": "Low rainfall preferred.",
        "season": "Zaid (summer).",
        "duration": "Around 75-95 days.",
        "guidance": "Sow on raised beds, use drip irrigation where possible and keep the crop pest-free early.",
        "problems": "Powdery mildew, downy mildew and fruit fly.",
        "harvest": "Harvest when fruit develops a sweet aroma and the rind colours.",
    },
    "wheat": {
        "emoji": "🌾", "category": "Cereal",
        "description": "A major cool-season cereal and staple food grain.",
        "soil": "Loamy and alluvial soils.",
        "temperature": "Cool, roughly 10-25 °C.",
        "water": "Moderate; critical at crown root and grain-filling stages.",
        "rainfall": "Low to moderate rainfall.",
        "season": "Rabi.",
        "duration": "Around 110-140 days.",
        "guidance": "Sow on a fine seedbed, apply split nitrogen and irrigate at crown root, flowering and grain stages.",
        "problems": "Rusts, aphids and weed competition.",
        "harvest": "Harvest when grains harden and the crop turns golden.",
    },
    "sugarcane": {
        "emoji": "🎍", "category": "Plantation",
        "description": "A long-duration crop grown for sugar and by-products.",
        "soil": "Deep loamy, alluvial and black soils.",
        "temperature": "Warm, roughly 20-35 °C.",
        "water": "High; needs regular irrigation.",
        "rainfall": "Moderate to high rainfall.",
        "season": "Kharif and Rabi planting windows.",
        "duration": "Around 10-14 months.",
        "guidance": "Plant healthy setts, earth up to support the crop and apply nitrogen in splits.",
        "problems": "Early shoot borer, top borer, red rot and waterlogging.",
        "harvest": "Harvest at optimum maturity when brix and sucrose peak.",
    },
}


def crop_guide_entry(crop: str) -> dict[str, Any]:
    """Return guide details for a crop, filling unavailable fields honestly."""
    entry = CROP_GUIDE.get(str(crop).lower())
    if not entry:
        return {
            "emoji": "🌱",
            "category": "Uncategorised",
            "description": _UNAVAILABLE,
            "soil": _UNAVAILABLE,
            "temperature": _UNAVAILABLE,
            "water": _UNAVAILABLE,
            "rainfall": _UNAVAILABLE,
            "season": _UNAVAILABLE,
            "duration": _UNAVAILABLE,
            "guidance": "Apply balanced NPK nutrition and maintain suitable irrigation for your soil and local climate.",
            "problems": _UNAVAILABLE,
            "harvest": _UNAVAILABLE,
        }
    return entry


def search_crops(query: str = "", category: str = "") -> list[str]:
    query = (query or "").strip().lower()
    crops = sorted(CROP_GUIDE.keys())
    if category and category != "All":
        crops = [c for c in crops if CROP_GUIDE[c]["category"] == category]
    if query:
        crops = [c for c in crops if query in c or query in CROP_GUIDE[c]["description"].lower()]
    return crops


# --------------------------------------------------------------------------
# Fertilizer guide
# --------------------------------------------------------------------------
FERTILIZER_GUIDE: dict[str, dict[str, Any]] = {
    "nitrogen": {
        "title": "Nitrogen (N)",
        "role": "Drives leaf and stem growth and gives crops their green colour (chlorophyll).",
        "deficiency": "Pale yellow leaves, stunted growth, starting on older leaves.",
        "excess": "Excessive vegetative growth, delayed maturity and risk of leaching into water bodies.",
        "sources": "Urea, ammonium sulphate, compost and green manure.",
        "principles": "Apply in splits through the season rather than all at once, and match it to crop stage.",
    },
    "phosphorus": {
        "title": "Phosphorus (P)",
        "role": "Supports root development, flowering and seed formation.",
        "deficiency": "Dull, dark green or purplish leaves with poor root growth.",
        "excess": "Largely immobile in soil and mainly affects nearby water quality.",
        "sources": "Single superphosphate, di-ammonium phosphate, bone meal.",
        "principles": "Best applied at or before sowing so it is available to young roots.",
    },
    "potassium": {
        "title": "Potassium (K)",
        "role": "Improves water regulation, stress tolerance, fruit quality and disease resistance.",
        "deficiency": "Scorched or browning leaf edges starting on older leaves.",
        "excess": "Can interfere with magnesium and calcium uptake.",
        "sources": "Muriate of potash, sulphate of potash, wood ash.",
        "principles": "Important around flowering and fruit development.",
    },
    "ph": {
        "title": "Soil pH",
        "role": "Controls how easily plants can take up nutrients. Near neutral suits most crops.",
        "deficiency": "Acidic soils lock up phosphorus and can be toxic in aluminium; alkaline soils reduce iron, zinc and manganese availability.",
        "excess": "Extremes in either direction reduce overall nutrient availability.",
        "sources": "Lime raises pH; elemental sulphur, gypsum or organic matter can lower it.",
        "principles": "Correct pH before adjusting nutrient levels; retest after treatment.",
    },
    "organic": {
        "title": "Organic fertilizers and manures",
        "role": "Add slow-release nutrients and improve soil structure, water retention and microbial life.",
        "deficiency": "Low organic matter leads to poor structure and weak nutrient cycling.",
        "excess": "Over-application of raw manure can cause salt build-up or nitrogen burn.",
        "sources": "Farmyard manure, compost, vermicompost, green manure and crop residues.",
        "principles": "Incorporate well-decomposed material before planting; combine with mineral fertilizers as needed.",
    },
    "application": {
        "title": "General application principles",
        "role": "Fertilizer works best when matched to soil tests, crop stage and local conditions.",
        "deficiency": "Applying blind guesses risks waste, crop damage and environmental harm.",
        "excess": "Never exceed label or extension recommendations.",
        "sources": "Follow manufacturer labels and official extension advisories.",
        "principles": "Base rates on a soil test, apply at the right stage, place nutrients near the root zone, and split nitrogen applications.",
    },
}

FERTILIZER_WARNINGS = [
    "Fertilizer requirements depend on a soil test, the crop stage and local conditions.",
    "This application does not calculate fertilizer dosages from a crop prediction.",
    "Do not base exact quantities on a predicted crop alone - get your soil tested.",
    "Over-application can damage crops and pollute groundwater.",
]
