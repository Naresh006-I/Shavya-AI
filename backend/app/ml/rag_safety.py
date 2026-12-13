from typing import Any
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Approved ICAR / NRRI / KVK / CIB&RC Agricultural Guidance Knowledge Base
ICAR_KVK_GUIDANCE = [
    {
        "id": "ICAR-BLIGHT",
        "crop": "Rice",
        "disease": "Blight",
        "source": "ICAR-NRRI / KVK Crop Protection Bulletin (Blight)",
        "en": "Leaf Blight (Bacterial Leaf Blight / Late Blight): Drain excess standing water, avoid top-dressing excess urea nitrogen during cloudy weather, and spray Copper Oxychloride 50% WP @ 2.5 g/L or Streptocycline (as per KVK supervision) if severity exceeds 15%. Observe a 7-day pre-harvest waiting period.",
        "hi": "झुलसा रोग (Blight): खेत से अतिरिक्त पानी निकालें, बादल छाए रहने पर अधिक यूरिया न डालें। प्रकोप 15% से अधिक होने पर कॉपर ऑक्सीक्लोराइड 50% WP @ 2.5 ग्राम/लीटर का छिड़काव करें। कटाई से 7 दिन पहले छिड़काव रोक दें।",
        "mr": "करपा रोग (Blight): शेतातील अतिरिक्त पाणी बाहेर काढा, ढगाळ हवामानात नत्राची जादा मात्रा टाळा. प्रादुर्भाव १५% पेक्षा जास्त असल्यास कॉपर ऑक्सिक्लोराईड ५०% WP @ २.५ ग्रॅम/लिटर फवारावे. काढणीपूर्वी ७ दिवस प्रतीक्षा काळ पाळा.",
        "ipm_steps": [
            "Drain standing water temporarily and avoid field-to-field irrigation runoff.",
            "Split nitrogen applications and apply potash to strengthen leaf cuticles.",
            "Remove severely blighted lower leaves before spraying.",
        ],
    },
    {
        "id": "ICAR-BROWN-SPOT",
        "crop": "Rice",
        "disease": "Brown Spot",
        "source": "ICAR-NRRI Brown Spot (Bipolaris oryzae) Management Guide",
        "en": "Brown Spot (Bipolaris oryzae): Brown spot often indicates potassium/zinc deficiency combined with humid stress. Apply balanced NPK + Zinc Sulphate, and if lesions spread on upper leaves, spray Mancozeb 75% WP @ 2.5 g/L or Propiconazole 25% EC @ 1 ml/L (14-day PHI).",
        "hi": "भूरा धब्बा रोग (Brown Spot): यह अक्सर पोटाश या जिंक की कमी और नमी के कारण होता है। संतुलित खाद व जिंक सल्फेट दें, और अधिक संक्रमण पर मैंकोज़ेब 75% WP @ 2.5 ग्राम/लीटर का छिड़काव करें (14 दिन प्रतीक्षा अवधि)।",
        "mr": "तपकिरी ठिपके रोग (Brown Spot): हा रोग पालाश व झिंकच्या कमतरतेमुळे वाढतो. संतुलित खते व झिंक सल्फेट द्या, आणि प्रादुर्भाव वाढल्यास मॅन्कोझेब ७५% WP @ २.५ ग्रॅम/लिटर फवारावे (१४ दिवस प्रतीक्षा काळ).",
        "ipm_steps": [
            "Correct potassium and zinc deficiency based on soil health card.",
            "Treat seeds with Pseudomonas fluorescens @ 10 g/kg before next sowing.",
            "Keep field bunds weed-free to remove alternate fungal hosts.",
        ],
    },
    {
        "id": "ICAR-TUNGRO",
        "crop": "Rice",
        "disease": "Tungro",
        "source": "ICAR-IIRR Rice Tungro Virus & Leafhopper Advisory",
        "en": "Tungro Disease (Rice Tungro Virus): Transmitted by Green Leafhopper (Nephotettix virescens) — fungicides DO NOT cure viral Tungro. Rogue and bury infected yellow-orange plants immediately, set light traps, and control leafhopper vectors using Neem NSKE 5% or Imidacloprid 17.8% SL @ 0.3 ml/L (21-day PHI).",
        "hi": "टुंग्रो विषाणु रोग (Tungro): यह रोग हरे फुदके (Green Leafhopper) कीट से फैलता है, इसलिए फफूंदनाशी काम नहीं करेगा। संक्रमित पीले-नारंगी पौधों को उखाड़कर दबा दें और कीट नियंत्रण के लिए नीम अर्क 5% या इमिडाक्लोप्रिड @ 0.3 मिली/लीटर का छिड़काव करें।",
        "mr": "टुंग्रो विषाणू रोग (Tungro): हा रोग हिरव्या तुडतुड्यांमुळे पसरतो, त्यामुळे बुरशीनाशक वापरू नका. पिवळी-केशरी झालेली झाडे उपटून नष्ट करा आणि तुडतुडे नियंत्रणासाठी निंबोळी अर्क ५% किंवा इमिडाक्लोप्रिड @ ०.३ मिली/लिटर फवारावे.",
        "ipm_steps": [
            "Uproot and destroy infected hills early to halt virus spread.",
            "Do NOT apply fungicides for viral Tungro.",
            "Monitor Green Leafhopper counts with sweep nets or yellow sticky traps.",
        ],
    },
    {
        "id": "ICAR-PEST-DAMAGE",
        "crop": "Rice",
        "disease": "Pest Damage",
        "source": "ICAR Integrated Pest Management (Leaf Folder / Stem Borer / Bollworm)",
        "en": "Insect Pest Damage: Install pheromone traps @ 5/hectare and bird perches @ 10/acre. Spray Neem Seed Kernel Extract (NSKE 5%) @ 5 ml/L as first-line IPM. If defoliation or bore damage exceeds Economic Threshold Level (ETL), apply Chlorantraniliprole 18.5% SC @ 0.3 ml/L or Emamectin Benzoate 5% SG @ 0.4 g/L.",
        "hi": "कीट क्षति प्रबंधन (Pest Damage): प्रति हेक्टेयर 5 फेरोमोन ट्रैप और पक्षियों के बैठने के लिए खूंटे लगाएं। पहले नीम अर्क (NSKE 5%) का छिड़काव करें। अधिक प्रकोप होने पर क्लोरेंट्रानिलिप्रोल 18.5% SC @ 0.3 मिली/लीटर का उपयोग करें।",
        "mr": "कीड नुकसान व्यवस्थापन (Pest Damage): हेक्टरी ५ कामगंध सापळे (फेरोमोन ट्रॅप) बसवा. प्रथम निंबोळी अर्क (NSKE ५%) फवारा. नुकसान आर्थिक मर्यादेपलीकडे गेल्यास क्लोरँट्रानिलीप्रोल १८.५% SC @ ०.३ मिली/लिटर फवारावे.",
        "ipm_steps": [
            "Install 5 pheromone traps per hectare and conserve natural spider/ladybird predators.",
            "Pull a rope across paddy canopy or clip damaged leaf tips before spraying.",
            "Spray Neem NSKE 5% before using synthetic insecticides.",
        ],
    },
    {
        "id": "ICAR-HEALTHY",
        "crop": "Rice",
        "disease": "Healthy",
        "source": "ICAR Preventive Crop Health & Weekly Scouting Guide",
        "en": "Healthy Crop Foliage: No chemical spray is needed. Continue scouting 10 plants per acre every 48 hours, maintain balanced nutrition, and monitor local weather humidity alerts.",
        "hi": "स्वस्थ फसल (Healthy): किसी भी रासायनिक छिड़काव की आवश्यकता नहीं है। हर 48 घंटे में खेत की निगरानी जारी रखें और मौसम की नमी पर ध्यान दें।",
        "mr": "निरोगी पीक (Healthy): सध्या कोणत्याही रासायनिक फवारणीची गरज नाही. दर ४८ तासांनी पिकाची पाहणी सुरू ठेवा आणि हवामानातील आर्द्रतेवर लक्ष ठेवा.",
        "ipm_steps": [
            "Do not apply preventive chemical fungicides on healthy leaves.",
            "Maintain pheromone trap monitoring for early pest warning.",
        ],
    },
    {
        "id": "ICAR-TOM-LB",
        "crop": "Tomato",
        "disease": "Tomato Late Blight",
        "source": "ICAR-IIHR / KVK Tomato IPM Package of Practices",
        "en": "Tomato Late Blight (Phytophthora infestans): Remove lower infected leaves immediately, avoid overhead irrigation in humid evenings, and spray Copper Oxychloride 50% WP @ 2.5 g/L (7-day PHI).",
        "hi": "टमाटर झुलसा रोग: नीचे की संक्रमित पत्तियां हटाएं और कॉपर ऑक्सीक्लोराइड 50% WP @ 2.5 ग्राम/लीटर का छिड़काव करें (7 दिन प्रतीक्षा अवधि)।",
        "mr": "टोमॅटो करपा रोग: खालची रोगग्रस्त पाने काढून कॉपर ऑक्सिक्लोराईड ५०% WP @ २.५ ग्रॅम/लिटर फवारावे (७ दिवस प्रतीक्षा काळ).",
        "ipm_steps": [
            "Prune infected lower foliage away from the plot.",
            "Avoid evening sprinkler irrigation when humidity > 80%.",
        ],
    },
]

# CIB&RC Approved Pesticide Safety Guard Registry
PESTICIDE_REGISTRY = [
    {
        "chemical": "Copper Oxychloride 50% WP",
        "approved_crops": ["Rice", "Tomato", "Onion", "Potato"],
        "target_pests": ["Blight", "Tomato Late Blight", "Onion Purple Blotch"],
        "max_dose_per_liter": 2.5,
        "unit": "g/L",
        "phi_days": 7,
        "bee_toxicity": "Low",
        "note": "Effective for bacterial & fungal blights; do not mix with strongly acidic sprays.",
    },
    {
        "chemical": "Mancozeb 75% WP",
        "approved_crops": ["Rice", "Tomato", "Onion", "Wheat"],
        "target_pests": ["Brown Spot", "Blight", "Tomato Early Blight", "Onion Purple Blotch"],
        "max_dose_per_liter": 2.5,
        "unit": "g/L",
        "phi_days": 14,
        "bee_toxicity": "Low",
        "note": "Wear protective mask during mixing and observe 14-day pre-harvest waiting period.",
    },
    {
        "chemical": "Imidacloprid 17.8% SL",
        "approved_crops": ["Rice", "Cotton", "Tomato"],
        "target_pests": ["Tungro", "Pest Damage", "Cotton Aphids / Whitefly"],
        "max_dose_per_liter": 0.3,
        "unit": "ml/L",
        "phi_days": 21,
        "bee_toxicity": "High - NEVER spray during crop flowering/bee foraging",
        "note": "Controls Green Leafhopper vector of Tungro virus; strictly respect 21-day PHI.",
    },
    {
        "chemical": "Chlorantraniliprole 18.5% SC",
        "approved_crops": ["Rice", "Cotton", "Tomato"],
        "target_pests": ["Pest Damage", "Cotton Bollworm"],
        "max_dose_per_liter": 0.3,
        "unit": "ml/L",
        "phi_days": 14,
        "bee_toxicity": "Low",
        "note": "Targeted lepidopteran pest control (stem borer, leaf folder, bollworm).",
    },
    {
        "chemical": "Tricyclazole 75% WP",
        "approved_crops": ["Rice"],
        "target_pests": ["Rice Blast", "Brown Spot"],
        "max_dose_per_liter": 0.6,
        "unit": "g/L",
        "phi_days": 30,
        "bee_toxicity": "Low",
        "note": "Long 30-day Pre-Harvest Interval; do not spray near grain maturity.",
    },
    {
        "chemical": "Emamectin Benzoate 5% SG",
        "approved_crops": ["Cotton", "Tomato", "Rice"],
        "target_pests": ["Pest Damage", "Cotton Bollworm"],
        "max_dose_per_liter": 0.4,
        "unit": "g/L",
        "phi_days": 10,
        "bee_toxicity": "Moderate - spray only in late afternoon",
        "note": "Wear gloves and mask; avoid drift near water bodies.",
    },
    {
        "chemical": "Neem Oil / NSKE 5%",
        "approved_crops": ["Rice", "Tomato", "Cotton", "Onion", "Wheat"],
        "target_pests": ["Pest Damage", "Tungro", "Blight", "Brown Spot", "Cotton Bollworm"],
        "max_dose_per_liter": 5.0,
        "unit": "ml/L",
        "phi_days": 1,
        "bee_toxicity": "Safe (Biopesticide)",
        "note": "Recommended first-line IPM biopesticide.",
    },
]


class GroundedAdvisoryEngine:
    """TF-IDF RAG engine grounded exclusively in ICAR/KVK/CIB&RC agricultural guidance."""

    def __init__(self) -> None:
        self.docs = ICAR_KVK_GUIDANCE
        corpus = [f"{d['crop']} {d['disease']} {d['en']} {d['hi']} {d['mr']}" for d in self.docs]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        self.doc_matrix = self.vectorizer.fit_transform(corpus)

    def query(self, question: str, language: str = "en", crop: str | None = None) -> dict[str, Any]:
        q_text = f"{crop or ''} {question}".strip()
        q_vec = self.vectorizer.transform([q_text])
        sims = cosine_similarity(q_vec, self.doc_matrix).flatten()

        for idx, doc in enumerate(self.docs):
            if crop and doc["crop"].lower() == crop.lower():
                sims[idx] += 0.12
            if doc["disease"].lower() in question.lower():
                sims[idx] += 0.25

        best_idx = int(np.argmax(sims))
        best_score = float(sims[best_idx])
        lang_key = language if language in ("en", "hi", "mr") else "en"

        if best_score < 0.05:
            fallback = {
                "en": "No exact ICAR/KVK advisory matched your query. Please capture a leaf photo or consult your local KVK expert before applying any chemical.",
                "hi": "आपके प्रश्न के लिए सटीक ICAR/KVK सलाह नहीं मिली। कृपया फसल की फोटो लें या स्थानीय KVK विशेषज्ञ से पूछें।",
                "mr": "तुमच्या प्रश्नासाठी अचूक ICAR/KVK सल्ला सापडला नाही. कृपया पानाचा फोटो काढा किंवा स्थानिक KVK तज्ज्ञांशी संपर्क साधा.",
            }
            return {
                "matched": False,
                "answer": fallback[lang_key],
                "source": "Shavya AI Safety Policy",
                "ipm_steps": [],
                "confidence": round(best_score, 2),
            }

        doc = self.docs[best_idx]
        return {
            "matched": True,
            "doc_id": doc["id"],
            "crop": doc["crop"],
            "disease": doc["disease"],
            "answer": doc[lang_key],
            "translations": {"en": doc["en"], "hi": doc["hi"], "mr": doc["mr"]},
            "ipm_steps": doc["ipm_steps"],
            "source": doc["source"],
            "confidence": round(min(0.99, best_score), 2),
        }

    def get_disease_advisory(self, crop: str, disease_label: str) -> dict[str, Any]:
        low = disease_label.lower()
        for doc in self.docs:
            if doc["disease"].lower() == low or doc["disease"].lower() in low:
                return {
                    "disease": disease_label,
                    "source": doc["source"],
                    "en": doc["en"],
                    "hi": doc["hi"],
                    "mr": doc["mr"],
                    "ipm_steps": doc["ipm_steps"],
                }
        if "healthy" in low:
            return {
                "disease": "Healthy",
                "source": "ICAR Preventive Crop Health Protocol",
                "en": f"Your {crop} foliage appears healthy. No chemical spray is needed; continue scouting 10 plants/acre every 48 hours and maintain balanced soil nutrition.",
                "hi": f"आपकी {crop} फसल स्वस्थ दिखती है। किसी रासायनिक छिड़काव की आवश्यकता नहीं है; हर 48 घंटे में निगरानी जारी रखें।",
                "mr": f"तुमचे {crop} पीक निरोगी दिसत आहे. कोणत्याही रासायनिक फवारणीची गरज नाही; दर ४८ तासांनी पाहणी सुरू ठेवा.",
                "ipm_steps": [
                    "Avoid unnecessary preventive chemical sprays.",
                    "Maintain balanced NPK nutrition and clean field bunds.",
                ],
            }
        if "uncertain" in low:
            return {
                "disease": "Uncertain / Low Confidence",
                "source": "Shavya AI Safety & Expert Escalation Policy",
                "en": f"Confidence is too low to confirm a specific disease on {crop}. Do not spray chemicals yet — retake a clear close-up photo in natural daylight or await KVK expert review.",
                "hi": f"{crop} में किसी रोग की पुष्टि के लिए विश्वास कम है। अभी रसायन न छिड़कें — दिन की रोशनी में स्पष्ट फोटो लें या KVK विशेषज्ञ की समीक्षा की प्रतीक्षा करें।",
                "mr": f"{crop} पिकावरील रोगाची खात्री करण्यासाठी विश्वास कमी आहे. सध्या फवारणी करू नका — स्वच्छ प्रकाशात जवळून फोटो काढा किंवा KVK तज्ज्ञांचा सल्ला घ्या.",
                "ipm_steps": [
                    "Hold all chemical sprays until an expert verifies the symptom.",
                    "Capture both upper and lower leaf surfaces in bright daylight.",
                ],
            }
        if "powdery mildew" in low:
            return {
                "disease": disease_label,
                "source": "ICAR Horticultural & Field Crop Powdery Mildew IPM",
                "en": f"Powdery Mildew detected on {crop}: Prune overcrowded shoots for airflow and spray Wettable Sulphur 80% WP @ 2 g/L (avoid >35°C) or Azoxystrobin 23% SC @ 1 ml/L (7-day PHI).",
                "hi": f"{crop} में चूर्णिल आसिता (Powdery Mildew) पाया गया है: घनी टहनियों की छंटाई करें और घुलनशील गंधक 80% WP @ 2 ग्राम/लीटर या एज़ोक्सिस्ट्रोबिन @ 1 मिली/लीटर का छिड़काव करें।",
                "mr": f"{crop} पिकावर भूरी (Powdery Mildew) रोग आढळला आहे: हवा खेळती ठेवा आणि पाण्यात विरघळणारे गंधक ८०% WP @ २ ग्रॅम/लिटर किंवा अझॉक्सिस्ट्रोबिन @ १ मिली/लिटर फवारावे.",
                "ipm_steps": ["Improve canopy sunlight and airflow.", "Avoid late-evening overhead irrigation."],
            }
        if "rust" in low:
            return {
                "disease": disease_label,
                "source": "ICAR Rust Disease Management Guide",
                "en": f"Rust detected on {crop}: Remove heavily rusted lower leaves and apply Mancozeb 75% WP @ 2.5 g/L (14-day PHI) or Propiconazole 25% EC @ 1 ml/L.",
                "hi": f"{crop} में रतुआ (Rust) रोग पाया गया है: संक्रमित पत्तियां हटाएं और मैंकोज़ेब 75% WP @ 2.5 ग्राम/लीटर का छिड़काव करें।",
                "mr": f"{crop} पिकावर तांबेरा (Rust) रोग आढळला आहे: रोगग्रस्त पाने काढून मॅन्कोझेब ७५% WP @ २.५ ग्रॅम/लिटर फवारावे.",
                "ipm_steps": ["Remove alternate weed hosts along field borders.", "Ensure balanced potash nutrition."],
            }
        if "virus" in low or "mosaic" in low or "curl" in low or "greening" in low:
            return {
                "disease": disease_label,
                "source": "ICAR Viral Disease & Vector Control Advisory",
                "en": f"Viral symptom ({disease_label}) detected on {crop}: Fungicides do NOT cure viruses. Rogue severely affected plants and control whitefly/aphid vectors using yellow sticky traps and Neem NSKE 5% @ 5 ml/L.",
                "hi": f"{crop} में विषाणु (Virus) लक्षण मिले हैं: फफूंदनाशी काम नहीं करेगा। संक्रमित पौधे हटाएं और सफेद मक्खी/माहू नियंत्रण के लिए नीम अर्क 5% व पीले चिपचिपे ट्रैप लगाएं।",
                "mr": f"{crop} पिकावर विषाणूजन्य लक्षणे आढळली आहेत: बुरशीनाशक वापरू नका. रोगग्रस्त झाडे काढून पिवळे चिकट सापळे व निंबोळी अर्क ५% फवारा.",
                "ipm_steps": ["Uproot severely infected plants early.", "Monitor whitefly/aphid vectors with yellow sticky traps."],
            }
        return {
            "disease": disease_label,
            "source": "ICAR General IPM Protocol",
            "en": f"Monitor {crop} closely for {disease_label}. Isolate severely affected foliage, avoid excess nitrogen, and follow approved IPM/CIB&RC guidelines.",
            "hi": f"{crop} में {disease_label} की निगरानी करें। प्रभावित पत्तियां हटाएं और प्रमाणित IPM सलाह अपनाएं।",
            "mr": f"{crop} पिकावर {disease_label} साठी लक्ष ठेवा. बाधित पाने काढून प्रमाणित IPM सल्ल्यानुसार उपाय करा.",
            "ipm_steps": [
                "Inspect field borders and remove severely infected leaves.",
                "Avoid spraying unapproved chemical mixtures.",
            ],
        }


def check_pesticide_safety(
    chemical: str,
    crop: str,
    target_pest: str,
    planned_dose_per_liter: float,
    days_to_harvest: int,
) -> dict[str, Any]:
    """Pesticide Safety Guard: verifies approved crop/pest use, safe dose, and Pre-Harvest Interval (PHI)."""
    entry = next((p for p in PESTICIDE_REGISTRY if p["chemical"].lower() == chemical.lower()), None)
    if not entry:
        return {
            "safe_to_apply": False,
            "status": "BLOCKED - Unlisted Chemical",
            "warnings": [f"'{chemical}' is not in the CIB&RC approved pesticide registry. Consult a KVK officer."],
            "approved_alternatives": [p["chemical"] for p in PESTICIDE_REGISTRY if crop in p["approved_crops"]],
        }

    warnings = []
    crop_ok = crop in entry["approved_crops"]
    pest_ok = any(target_pest.lower() in tp.lower() or tp.lower() in target_pest.lower() for tp in entry["target_pests"])
    dose_ok = planned_dose_per_liter <= entry["max_dose_per_liter"]
    phi_ok = days_to_harvest >= entry["phi_days"]

    if not crop_ok:
        warnings.append(f"NOT APPROVED for {crop}. Approved crops: {', '.join(entry['approved_crops'])}.")
    if not pest_ok:
        warnings.append(f"Not labeled for '{target_pest}'. Target pests: {', '.join(entry['target_pests'])}.")
    if not dose_ok:
        warnings.append(
            f"Overdose risk! Planned {planned_dose_per_liter} {entry['unit']} exceeds safe max {entry['max_dose_per_liter']} {entry['unit']}."
        )
    if not phi_ok:
        warnings.append(
            f"Pre-Harvest Interval (PHI) violation! Minimum waiting period is {entry['phi_days']} days, but harvest is in {days_to_harvest} days."
        )

    safe = crop_ok and dose_ok and phi_ok
    return {
        "safe_to_apply": safe,
        "status": "APPROVED" if (safe and pest_ok) else ("CAUTION" if safe else "BLOCKED"),
        "chemical": entry["chemical"],
        "recommended_max_dose": f"{entry['max_dose_per_liter']} {entry['unit']}",
        "required_phi_days": entry["phi_days"],
        "bee_toxicity": entry["bee_toxicity"],
        "safety_note": entry["note"],
        "warnings": warnings,
        "approved_alternatives": [
            p["chemical"] for p in PESTICIDE_REGISTRY
            if crop in p["approved_crops"] and days_to_harvest >= p["phi_days"]
        ],
    }


rag_engine = GroundedAdvisoryEngine()
