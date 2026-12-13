from typing import Any

# Universal Crop Catalog across Vegetables, Fruits, Cereals, Commercial Crops, Pulses, and Medicinal/Leafy Plants
CROP_CATALOG: list[dict[str, str]] = [
    # Vegetables
    {"name": "Tomato", "category": "Vegetable", "prompt": "a leaf or plant of Tomato (Solanum lycopersicum)"},
    {"name": "Potato", "category": "Vegetable", "prompt": "a leaf or plant of Potato (Solanum tuberosum)"},
    {"name": "Brinjal (Eggplant)", "category": "Vegetable", "prompt": "a leaf or plant of Brinjal / Eggplant (Solanum melongena)"},
    {"name": "Chilli / Bell Pepper", "category": "Vegetable", "prompt": "a leaf or plant of Chilli pepper or Bell pepper (Capsicum)"},
    {"name": "Onion", "category": "Vegetable", "prompt": "a tubular green leaf or plant of Onion (Allium cepa)"},
    {"name": "Cabbage", "category": "Vegetable", "prompt": "leaves or head of Cabbage (Brassica oleracea)"},
    {"name": "Cauliflower", "category": "Vegetable", "prompt": "leaves or curd of Cauliflower (Brassica oleracea)"},
    {"name": "Okra (Bhindi)", "category": "Vegetable", "prompt": "a lobed palmate leaf or plant of Okra / Ladyfinger (Abelmoschus esculentus)"},
    {"name": "Cucumber", "category": "Vegetable", "prompt": "a leaf or vine of Cucumber (Cucumis sativus)"},
    {"name": "Squash / Pumpkin", "category": "Vegetable", "prompt": "a broad rough leaf of Squash or Pumpkin (Cucurbita)"},
    {"name": "Spinach", "category": "Leafy Vegetable", "prompt": "green leaves of Spinach (Spinacia oleracea)"},
    {"name": "Fenugreek (Methi)", "category": "Leafy Vegetable", "prompt": "small trifoliate leaves of Fenugreek (Trigonella)"},
    # Fruits
    {"name": "Mango", "category": "Fruit", "prompt": "a long glossy leaf or branch of Mango tree (Mangifera indica)"},
    {"name": "Banana", "category": "Fruit", "prompt": "a large broad leaf of Banana plant (Musa)"},
    {"name": "Apple", "category": "Fruit", "prompt": "a serrated oval leaf of Apple tree (Malus domestica)"},
    {"name": "Grapes", "category": "Fruit", "prompt": "a lobed leaf of Grapevine (Vitis vinifera)"},
    {"name": "Citrus (Orange / Lemon)", "category": "Fruit", "prompt": "a glossy citrus leaf of Orange or Lemon tree (Citrus)"},
    {"name": "Papaya", "category": "Fruit", "prompt": "a deeply lobed palmate leaf of Papaya (Carica papaya)"},
    {"name": "Pomegranate", "category": "Fruit", "prompt": "small narrow glossy leaves of Pomegranate (Punica granatum)"},
    {"name": "Guava", "category": "Fruit", "prompt": "an oval veined leaf of Guava (Psidium guajava)"},
    {"name": "Strawberry", "category": "Fruit", "prompt": "a trifoliate serrated leaf of Strawberry plant (Fragaria)"},
    {"name": "Peach", "category": "Fruit", "prompt": "a narrow lance-shaped leaf of Peach tree (Prunus persica)"},
    {"name": "Cherry", "category": "Fruit", "prompt": "a leaf of Cherry tree (Prunus avium)"},
    {"name": "Blueberry", "category": "Fruit", "prompt": "small oval leaves of Blueberry bush (Vaccinium)"},
    {"name": "Raspberry", "category": "Fruit", "prompt": "a serrated compound leaf of Raspberry (Rubus)"},
    # Cereals
    {"name": "Rice (Paddy)", "category": "Cereal", "prompt": "a long narrow grass-like leaf of Rice paddy (Oryza sativa)"},
    {"name": "Wheat", "category": "Cereal", "prompt": "a narrow blade leaf or ear of Wheat crop (Triticum aestivum)"},
    {"name": "Maize (Corn)", "category": "Cereal", "prompt": "a broad long ribbon leaf of Maize or Corn (Zea mays)"},
    # Commercial Crops
    {"name": "Cotton", "category": "Commercial Crop", "prompt": "a lobed leaf or boll of Cotton plant (Gossypium)"},
    {"name": "Sugarcane", "category": "Commercial Crop", "prompt": "long sharp-edged leaves or stalk of Sugarcane (Saccharum)"},
    {"name": "Tea", "category": "Commercial Crop", "prompt": "serrated glossy leaves of Tea bush (Camellia sinensis)"},
    {"name": "Coffee", "category": "Commercial Crop", "prompt": "wavy dark green glossy leaves of Coffee plant (Coffea)"},
    {"name": "Coconut", "category": "Commercial Crop", "prompt": "pinnate fronds of Coconut palm (Cocos nucifera)"},
    # Pulses & Legumes / Oilseeds
    {"name": "Soybean", "category": "Pulse / Legume", "prompt": "trifoliate oval leaves of Soybean plant (Glycine max)"},
    {"name": "Chickpea", "category": "Pulse / Legume", "prompt": "tiny compound pinnate leaflets of Chickpea (Cicer arietinum)"},
    {"name": "Pigeonpea (Tur)", "category": "Pulse / Legume", "prompt": "narrow trifoliate leaves of Pigeonpea (Cajanus cajan)"},
    {"name": "Groundnut (Peanut)", "category": "Pulse / Legume", "prompt": "four-leaflet compound leaf of Groundnut / Peanut (Arachis hypogaea)"},
    # Medicinal & Spice Plants
    {"name": "Tulsi (Holy Basil)", "category": "Medicinal Plant", "prompt": "aromatic serrated leaves of Tulsi / Holy Basil (Ocimum tenuiflorum)"},
    {"name": "Neem", "category": "Medicinal Plant", "prompt": "curved serrated pinnate leaflets of Neem tree (Azadirachta indica)"},
    {"name": "Aloe Vera", "category": "Medicinal Plant", "prompt": "thick succulent toothed leaves of Aloe Vera"},
    {"name": "Turmeric", "category": "Medicinal Plant", "prompt": "broad oblong pleated leaves of Turmeric plant (Curcuma longa)"},
]

# Disease-specific agricultural treatment profiles (grounded in ICAR / PlantVillage / Extension protocols)
DISEASE_PROFILES: dict[str, dict[str, Any]] = {
    "Healthy": {
        "health_status": "Healthy",
        "symptoms": [
            "Uniform natural green leaf coloration with intact chlorophyll",
            "No necrotic lesions, fungal spore mats, rust pustules, or insect chewing holes",
        ],
        "possible_causes": ["Optimal crop vigor, adequate soil moisture, and balanced nutrition"],
        "recommended_treatment": [
            "No curative pesticide or fungicide treatment is required.",
            "Continue regular field scouting (10 plants/acre every 2–3 days).",
        ],
        "organic_treatment": [
            "Maintain soil microbial health with vermicompost or Trichoderma-enriched FYM.",
            "Optionally spray diluted Neem NSKE 3% only as a preventive repellent during peak pest season.",
        ],
        "chemical_treatment": ["None required — avoid unnecessary preventive chemical sprays."],
        "prevention_methods": [
            "Ensure proper plant spacing and field drainage.",
            "Monitor local weather humidity and pheromone trap counts.",
        ],
        "fertilizer_and_crop_care": [
            "Follow soil-test-based NPK schedule; avoid excess nitrogen top-dressing.",
            "Provide light, timely irrigation without waterlogging.",
        ],
        "risk_factors": [
            "Low immediate disease risk — watch for sudden spikes in humidity (>80%) or prolonged cloudy weather.",
            "Avoid excess nitrogen fertilization that produces soft tissue attractive to pests.",
        ],
        "expected_outcome": "With continued scouting and balanced nutrition, the crop is expected to maintain full photosynthetic vigor and normal yield potential without chemical intervention.",
    },
    "Blight": {
        "health_status": "Diseased",
        "symptoms": [
            "Water-soaked dark brown, tan, or black necrotic blotches expanding along leaf margins or tips",
            "Yellow chlorotic halo surrounding dying leaf tissue under humid conditions",
        ],
        "possible_causes": [
            "Fungal/oomycete infection (Phytophthora / Alternaria) or bacterial blight (Xanthomonas)",
            "Prolonged leaf wetness, high humidity (>80%), splash dispersal from rain or overhead irrigation",
        ],
        "recommended_treatment": [
            "Immediately prune and safely destroy severely blighted lower leaves outside the field.",
            "Stop overhead sprinkler irrigation and drain excess standing water.",
            "Apply recommended copper/contact fungicide or targeted bactericide if severity exceeds 15%.",
        ],
        "organic_treatment": [
            "Spray Trichoderma viride or Pseudomonas fluorescens bio-formulation @ 5 g/L on foliage.",
            "Apply potassium bicarbonate or Neem oil emulsion during early lesion onset.",
        ],
        "chemical_treatment": [
            "Copper Oxychloride 50% WP @ 2.5 g/L (observe 7-day pre-harvest interval).",
            "For severe fungal late blight: Cymoxanil 8% + Mancozeb 64% WP @ 2 g/L (14-day PHI).",
        ],
        "prevention_methods": [
            "Use disease-free certified seed and Trichoderma seed treatment.",
            "Follow 2–3 year crop rotation and avoid dense planting.",
        ],
        "fertilizer_and_crop_care": [
            "Avoid excess urea/nitrogen during cloudy weather; supplement Muriate of Potash (MOP) to thicken leaf cuticles.",
        ],
        "risk_factors": [
            "Relative humidity above 80% with night dew or frequent rain accelerates blight lesion expansion.",
            "Overhead sprinkler irrigation, dense canopy, and excess nitrogen rapidly increase spread risk.",
        ],
        "expected_outcome": "Early leaf pruning plus drainage and timely copper/bio-fungicide treatment typically halts spread within 5–7 days, preserving upper canopy and yield; untreated severe blight can defoliate 40–70% of foliage.",
    },
    "Brown Spot": {
        "health_status": "Diseased",
        "symptoms": [
            "Circular to oval dark-brown lesions with lighter grey-brown centers and yellow margins",
            "Coalescing spots leading to premature leaf senescence and reduced grain/fruit fill",
        ],
        "possible_causes": [
            "Fungal pathogen (Bipolaris oryzae / Cercospora / Alternaria leaf spot)",
            "Often aggravated by Potassium, Silicon, or Zinc deficiency and moisture stress",
        ],
        "recommended_treatment": [
            "Correct underlying Potassium and Zinc nutrition immediately.",
            "Spray broad-spectrum protective fungicide if upper canopy leaves show spreading spots.",
        ],
        "organic_treatment": [
            "Foliar spray of Pseudomonas fluorescens @ 5 g/L or fermented buttermilk/cow-urine bio-extract (1:10).",
            "Incorporate potash-rich wood ash or organic compost around the root zone.",
        ],
        "chemical_treatment": [
            "Mancozeb 75% WP @ 2.5 g/L (14-day PHI) or Propiconazole 25% EC @ 1 ml/L (21-day PHI).",
        ],
        "prevention_methods": [
            "Hot-water or Pseudomonas seed treatment prior to sowing.",
            "Clear crop residues and grassy weeds along field bunds.",
        ],
        "fertilizer_and_crop_care": [
            "Apply Zinc Sulphate (25 kg/ha basal or 0.5% foliar spray) and balanced Potash (K2O).",
        ],
        "risk_factors": [
            "Potassium/Zinc-deficient soils and alternating wet-dry moisture stress sharply raise spot susceptibility.",
            "Infected crop residue left on bunds serves as a spore source for nearby plots.",
        ],
        "expected_outcome": "Correcting Potash/Zinc nutrition alongside targeted fungicide recovery limits upper-leaf spotting within 7–10 days and protects grain/fruit filling.",
    },
    "Tungro": {
        "health_status": "Diseased",
        "symptoms": [
            "Bright yellow-to-orange leaf discoloration progressing from leaf tips downward",
            "Stunted plant growth, reduced tillering, and mottled young leaves",
        ],
        "possible_causes": [
            "Viral infection (Rice Tungro Bacilliform + Spherical Virus) or similar leafhopper-transmitted virus",
            "Spread by Green Leafhopper (Nephotettix virescens) vectors — NOT a fungal disease",
        ],
        "recommended_treatment": [
            "Rogue (uproot) and bury infected yellow-orange hills immediately to stop spread to healthy neighbors.",
            "Do NOT spray fungicides — they are ineffective against viruses.",
            "Control Green Leafhopper vectors in surrounding healthy plots.",
        ],
        "organic_treatment": [
            "Spray Neem Seed Kernel Extract (NSKE 5%) @ 5 ml/L or Neem oil (1500 ppm) @ 3 ml/L to repel leafhoppers.",
            "Install yellow sticky traps and light traps to monitor vector adults.",
        ],
        "chemical_treatment": [
            "For severe leafhopper vector load: Imidacloprid 17.8% SL @ 0.3 ml/L (21-day PHI; avoid spraying during flowering/bee foraging).",
        ],
        "prevention_methods": [
            "Plant Tungro-tolerant varieties and synchronize planting dates across neighboring fields.",
            "Remove grassy weed hosts and volunteer ratoon plants between seasons.",
        ],
        "fertilizer_and_crop_care": [
            "Avoid excessive nitrogen which attracts sap-sucking leafhoppers; apply balanced NPK + Zinc.",
        ],
        "risk_factors": [
            "Active Green Leafhopper populations can spread Tungro virus rapidly across adjacent young plants.",
            "Staggered planting dates and grassy bund weeds allow vectors to migrate continuously.",
        ],
        "expected_outcome": "Prompt roguing of infected hills and vector suppression protects neighboring healthy plants from viral stunting; already-infected plants cannot recover chemically and should be removed early.",
    },
    "Pest Damage": {
        "health_status": "Diseased",
        "symptoms": [
            "Chewed leaf margins, irregular holes, skeletonized patches, folded leaves, or silvery sap-sucking streaks",
            "Visible frass, webbing, leaf mining tracks, or curled distorted shoots",
        ],
        "possible_causes": [
            "Insect pests such as caterpillars, stem borers, leaf folders, bollworms, aphids, thrips, or spider mites",
            "Warm dry spells or mono-cropping favoring rapid pest buildup",
        ],
        "recommended_treatment": [
            "Inspect undersides of leaves to verify pest stage (egg, larva, nymph, or mite).",
            "Use mechanical removal (clipping folded/egg-mass leaves) and pheromone traps (@ 5/ha).",
            "Apply botanical NSKE 5% first; escalate to targeted insecticide only above Economic Threshold Level (ETL).",
        ],
        "organic_treatment": [
            "Neem Oil / NSKE 5% @ 5 ml/L (1-day PHI, pollinator-safe).",
            "Bacillus thuringiensis (Bt) @ 2 g/L for caterpillars, or Beauveria bassiana @ 5 g/L for sucking/chewing pests.",
        ],
        "chemical_treatment": [
            "For caterpillars/borers: Chlorantraniliprole 18.5% SC @ 0.3 ml/L (14-day PHI) or Emamectin Benzoate 5% SG @ 0.4 g/L (10-day PHI).",
            "For mites: Spiromesifen or Wettable Sulphur 80% WP @ 2 g/L.",
        ],
        "prevention_methods": [
            "Install bird perches (10/acre) and conserve ladybird beetles, spiders, and lacewings.",
            "Avoid broad-spectrum pyrethroids that kill natural predators and cause pest resurgence.",
        ],
        "fertilizer_and_crop_care": [
            "Keep canopy lush but not overly succulent (avoid excess nitrogen that attracts aphids and borers).",
        ],
        "risk_factors": [
            "Warm dry spells, lack of pheromone/trap monitoring, and loss of natural predators accelerate pest outbreaks.",
            "Broad-spectrum pyrethroid misuse often triggers secondary mite/aphid resurgence.",
        ],
        "expected_outcome": "Mechanical removal + Neem NSKE 5% or targeted larvicide reduces active feeding within 3–5 days, allowing new flush leaves to recover cleanly.",
    },
    "Powdery Mildew": {
        "health_status": "Diseased",
        "symptoms": [
            "White to grey powdery talcum-like fungal patches on upper/lower leaf surfaces",
            "Leaf curling, yellowing, and premature defoliation in warm dry days with cool humid nights",
        ],
        "possible_causes": [
            "Obligate biotrophic fungi (Erysiphe / Podosphaera / Leveillula / Oidium)",
            "Dense shaded canopy and moderate temperatures (20–28°C) with high night humidity",
        ],
        "recommended_treatment": [
            "Prune dense overcrowded shoots to improve sunlight and airflow.",
            "Apply sulfur or bio-fungicide early at first white powder appearance.",
        ],
        "organic_treatment": [
            "Spray Wettable Sulphur 80% WP @ 2 g/L (avoid spraying when daytime temp exceeds 35°C) or Potassium Bicarbonate @ 5 g/L.",
            "Ampelomyces quisqualis bio-fungicide or Neem oil @ 3 ml/L.",
        ],
        "chemical_treatment": [
            "Azoxystrobin 23% SC @ 1 ml/L (7-day PHI) or Hexaconazole 5% EC @ 1.5 ml/L (14-day PHI).",
        ],
        "prevention_methods": [
            "Maintain wide row spacing and remove infected pruning debris.",
            "Avoid overhead irrigation late in the afternoon.",
        ],
        "fertilizer_and_crop_care": [
            "Balance Potassium and Calcium nutrition; avoid excess nitrogen flushes.",
        ],
        "risk_factors": [
            "Warm dry days paired with cool humid nights and shaded dense foliage favor rapid powdery spore spread.",
        ],
        "expected_outcome": "Canopy thinning and sulfur/strobilurin application clears surface mycelia in 5–7 days and prevents blossom or pod drop.",
    },
    "Rust": {
        "health_status": "Diseased",
        "symptoms": [
            "Raised orange, reddish-brown, or yellow powdery pustules on leaf undersides or stems",
            "Chlorotic halos and leaf drying when pustules rupture",
        ],
        "possible_causes": [
            "Rust fungi (Puccinia / Uromyces / Gymnosporangium / Phakopsora)",
            "Wind-borne spores combined with morning dew and moderate temperatures",
        ],
        "recommended_treatment": [
            "Remove heavily rusted leaves and control alternate weed hosts.",
            "Apply protective/systemic triazole or strobilurin fungicide if spreading across flag/upper leaves.",
        ],
        "organic_treatment": [
            "Wettable Sulphur 80% WP @ 2.5 g/L or Neem oil + baking soda preventive foliar wash.",
        ],
        "chemical_treatment": [
            "Mancozeb 75% WP @ 2.5 g/L (14-day PHI) or Propiconazole 25% EC @ 1 ml/L (21-day PHI).",
        ],
        "prevention_methods": [
            "Grow rust-resistant varieties and ensure early timely sowing.",
        ],
        "fertilizer_and_crop_care": [
            "Adequate Potassium and Phosphorus support stronger epidermal resistance.",
        ],
        "risk_factors": [
            "Wind-borne spores combined with morning dew and moderate temperatures (18–26°C) drive rapid pustule multiplication.",
        ],
        "expected_outcome": "Timely protectant or triazole treatment stops new rust pustules within 7–10 days and safeguards upper leaves during grain/fruit filling.",
    },
    "Bacterial Spot": {
        "health_status": "Diseased",
        "symptoms": [
            "Small, dark, water-soaked angular spots limited by leaf veins, sometimes turning shot-hole",
            "Yellow halos around dark greasy lesions on leaves and fruits",
        ],
        "possible_causes": [
            "Bacterial pathogens (Xanthomonas / Pseudomonas species)",
            "Warm rain splash, contaminated seed, and mechanical handling when foliage is wet",
        ],
        "recommended_treatment": [
            "Avoid working in the field while leaves are wet to prevent bacterial spread.",
            "Apply copper-based bactericide early before widespread defoliation.",
        ],
        "organic_treatment": [
            "Copper Hydroxide / Copper Oxychloride @ 2 g/L + Bacillus subtilis bio-spray.",
        ],
        "chemical_treatment": [
            "Copper Oxychloride 50% WP @ 2.5 g/L (7-day PHI). Rotate sprays to avoid copper buildup.",
        ],
        "prevention_methods": [
            "Use hot-water treated certified seeds and sanitize pruning tools.",
        ],
        "fertilizer_and_crop_care": [
            "Switch to drip or furrow irrigation; maintain balanced Calcium and Potassium.",
        ],
        "risk_factors": [
            "Rain splash, wind-driven moisture, and handling wet foliage spread bacterial ooze rapidly between plants.",
        ],
        "expected_outcome": "Avoiding wet-field work and applying copper bactericide reduces new lesion formation within 5–7 days.",
    },
    "Viral Disease (Mosaic / Leaf Curl)": {
        "health_status": "Diseased",
        "symptoms": [
            "Upward or downward leaf curling, puckering, vein clearing, and yellow-green mosaic mottling",
            "Stunted shoots, shortened internodes, and flower/fruit drop",
        ],
        "possible_causes": [
            "Plant viruses (Begomovirus, Mosaic Virus, Citrus Greening / HLB) transmitted by whiteflies, aphids, or psyllids",
        ],
        "recommended_treatment": [
            "Uproot and destroy severely infected plants early — chemicals/fungicides cannot cure viral DNA/RNA.",
            "Focus strictly on controlling whitefly/aphid insect vectors on healthy plants.",
        ],
        "organic_treatment": [
            "Install yellow sticky traps @ 15/acre and spray Neem oil / NSKE 5% @ 5 ml/L.",
            "Use reflective silver mulch in vegetable nurseries.",
        ],
        "chemical_treatment": [
            "To suppress whitefly/aphid vectors only: Thiamethoxam 25% WG @ 0.3 g/L or Imidacloprid 17.8% SL @ 0.3 ml/L (21-day PHI; avoid during flowering).",
        ],
        "prevention_methods": [
            "Raise seedlings under insect-proof 40-mesh nylon nets and plant virus-tolerant hybrids.",
        ],
        "fertilizer_and_crop_care": [
            "Spray sea-weed/micronutrient tonic (Zinc + Boron) on healthy plants to improve stress tolerance.",
        ],
        "risk_factors": [
            "High whitefly or aphid populations in warm weather rapidly vector viral mosaic/curl across young plots.",
        ],
        "expected_outcome": "Removing virus-source plants and suppressing whitefly/aphid vectors prevents field-wide yield loss; healthy neighbors continue normal growth.",
    },
    "Nutrient Deficiency": {
        "health_status": "Diseased",
        "symptoms": [
            "Uniform pale yellowing of older leaves (Nitrogen) or interveinal yellowing with green veins (Iron/Magnesium/Zinc)",
            "Marginal leaf scorching (Potassium) without distinct fungal spore rings",
        ],
        "possible_causes": [
            "Soil macronutrient/micronutrient depletion, high/low soil pH locking up nutrients, or root waterlogging",
        ],
        "recommended_treatment": [
            "Do NOT apply fungicides or insecticides — treat the soil/foliar nutrient imbalance.",
            "Perform a soil/water pH test and apply targeted chelated micronutrients or NPK.",
        ],
        "organic_treatment": [
            "Apply well-decomposed vermicompost, Jeevamrut, or seaweed liquid extract @ 3 ml/L.",
        ],
        "chemical_treatment": [
            "Foliar spray of balanced water-soluble NPK 19:19:19 @ 5 g/L + Chelated Micronutrient mix (Zn/Fe/Mg) @ 1–2 g/L.",
        ],
        "prevention_methods": [
            "Follow annual soil health card testing and incorporate green manure.",
        ],
        "fertilizer_and_crop_care": [
            "Adjust soil pH (lime for acidic soil, gypsum/organic matter for alkaline soil) and prevent root-zone compaction.",
        ],
        "risk_factors": [
            "Waterlogged roots, extreme soil pH, or unamended sandy soils lock up Nitrogen, Zinc, and Iron availability.",
        ],
        "expected_outcome": "Foliar NPK + chelated micronutrient correction typically restores green chlorophyll in newly emerging leaves within 7–14 days.",
    },
    "Uncertain": {
        "health_status": "Uncertain",
        "symptoms": [
            "Visual features are ambiguous, blurred, poorly lit, or belong to an unsupported/uncommon condition",
        ],
        "possible_causes": [
            "Low image contrast, distant shot, mixed symptoms, or crop/disease outside high-confidence training coverage",
        ],
        "recommended_treatment": [
            "Do NOT spray chemicals based on an uncertain reading.",
            "Retake a sharp close-up photo of a single affected leaf in natural daylight or submit to a KVK Expert for review.",
        ],
        "organic_treatment": ["Isolate visibly damaged leaves pending expert confirmation."],
        "chemical_treatment": ["Hold all chemical sprays until confirmed by a KVK agricultural officer."],
        "prevention_methods": ["Capture clear, focused photos showing both upper and lower leaf surfaces."],
        "fertilizer_and_crop_care": ["Maintain normal irrigation and monitor progression over 48 hours."],
        "risk_factors": [
            "Spraying unverified chemicals based on an ambiguous photo risks phytotoxicity, residue violations, and wasted input cost.",
        ],
        "expected_outcome": "Retaking a sharp daylight close-up or consulting an agricultural expert ensures accurate targeted action before symptoms escalate.",
    },
}


def map_disease_to_profile_key(disease_name: str) -> str:
    low = disease_name.lower()
    if "healthy" in low:
        return "Healthy"
    if "uncertain" in low or "unconfirmed" in low or "unknown" in low:
        return "Uncertain"
    if "tungro" in low:
        return "Tungro"
    if "brown spot" in low or "leaf spot" in low or "septoria" in low or "target spot" in low or "cercospora" in low or "scorch" in low or "anthracnose" in low:
        return "Brown Spot"
    if "powdery mildew" in low:
        return "Powdery Mildew"
    if "rust" in low:
        return "Rust"
    if "bacterial" in low or "scab" in low:
        return "Bacterial Spot"
    if "virus" in low or "mosaic" in low or "curl" in low or "greening" in low:
        return "Viral Disease (Mosaic / Leaf Curl)"
    if "pest" in low or "mite" in low or "borer" in low or "bollworm" in low or "aphid" in low or "thrips" in low:
        return "Pest Damage"
    if "deficien" in low or "chlorosis" in low or "nutrient" in low:
        return "Nutrient Deficiency"
    if "blight" in low or "black rot" in low or "esca" in low or "mold" in low:
        return "Blight"
    return "Blight"


def build_comprehensive_guidance(
    crop_name: str,
    crop_category: str,
    disease_name: str,
    health_status: str,
    severity_pct: float = 0.0,
    confidence: float = 0.0,
) -> dict[str, Any]:
    key = map_disease_to_profile_key(disease_name if health_status != "Healthy" else "Healthy")
    base = DISEASE_PROFILES.get(key, DISEASE_PROFILES["Uncertain"])
    if health_status == "Healthy":
        risk_level = "Low Risk"
    elif severity_pct >= 35.0:
        risk_level = "High Risk (Immediate Action Recommended)"
    elif severity_pct >= 15.0:
        risk_level = "Moderate Risk (Timely IPM Recommended)"
    else:
        risk_level = "Low-to-Moderate Early Risk"

    return {
        "crop": crop_name,
        "crop_category": crop_category,
        "health_status": health_status,
        "disease_name": "None (Healthy Plant)" if health_status == "Healthy" else disease_name,
        "risk_level": risk_level,
        "symptoms": base["symptoms"],
        "possible_causes": base["possible_causes"],
        "risk_factors": base["risk_factors"],
        "recommended_treatment": base["recommended_treatment"],
        "organic_treatment": base["organic_treatment"],
        "chemical_treatment": base["chemical_treatment"],
        "prevention_methods": base["prevention_methods"],
        "fertilizer_and_crop_care": base["fertilizer_and_crop_care"],
        "expected_outcome": base["expected_outcome"],
        "justification": (
            f"Identified {crop_name} ({crop_category}) with {round(confidence * 100)}% model confidence "
            f"and {severity_pct}% symptomatic leaf area ({risk_level})."
        ),
    }
