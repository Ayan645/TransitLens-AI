"""Concise EN / HI / MR localization helpers for TransitLens-AI."""

from __future__ import annotations

from transitlens.models import Language, Mode, Preference

PREFERENCE_LABELS: dict[Language, dict[Preference, str]] = {
    "en": {
        "fastest": "Fastest",
        "fewest_transfers": "Fewest transfers",
        "lowest_fare": "Lowest fare",
    },
    "hi": {
        "fastest": "सबसे तेज़",
        "fewest_transfers": "सबसे कम बदलाव",
        "lowest_fare": "सबसे कम किराया",
    },
    "mr": {
        "fastest": "सर्वात जलद",
        "fewest_transfers": "कमीत कमी बदल",
        "lowest_fare": "सर्वात कमी भाडे",
    },
}

MODE_LABELS: dict[Language, dict[Mode, str]] = {
    "en": {"metro": "Metro", "bus": "Bus", "walk": "Walk"},
    "hi": {"metro": "मेट्रो", "bus": "बस", "walk": "पैदल"},
    "mr": {"metro": "मेट्रो", "bus": "बस", "walk": "चालत"},
}

STRINGS: dict[Language, dict[str, str]] = {
    "en": {
        "same_station": "You are already at {station}. No transit trip is needed.",
        "route_summary": (
            "{pref} route from {origin} to {destination}: {duration} min, "
            "₹{fare}, {transfers} transfer(s)."
        ),
        "ride_step": "Take {line} ({mode}) from {origin} to {destination} ({stops} stop(s), {duration} min, ₹{fare}).",
        "ride_step_delay": " Includes ~{delay} min simulated delay.",
        "transfer_step": "Transfer to {line} ({mode}) at {origin} (est. {wait} min wait), then ride to {destination} ({stops} stop(s), {duration} min, ₹{fare}).",
        "walk_step": "Walk from {origin} to {destination} ({distance} km, {duration} min, ₹0).",
        "ask_plan_ok": "Planned the {pref} illustrative route from {origin} to {destination}.",
        "ask_need_origin": "I spotted {destination}, but I need a starting station too. Try: \"Fastest route from Shivajinagar to {destination}\".",
        "ask_need_destination": "I spotted {origin}, but I need a destination too. Try: \"Cheapest way from {origin} to Swargate\".",
        "ask_alerts": "Here are {count} active simulated disruption alert(s) on the sample Pune network.",
        "ask_stations": "The illustrative Pune network includes {count} stations across 2 metro lines, 3 bus corridors, and 2 walking transfers.",
        "ask_unknown": "I could not match both stations in that query. Try naming an origin and destination from the sample Pune network.",
        "ask_no_route": "No route could be found between {origin} and {destination} with the current line restrictions.",
        "no_service": "No route from {origin} to {destination} is available in this network.",
        "sign_summary_found": "Detected {lines} line reference(s) and {stations} station reference(s) from your sign input.",
        "sign_summary_none": "Uploaded sign accepted and validated offline. Add a short text hint (line code or station name) for deterministic lookup, or enable Gemini vision for OCR.",
        "sign_advisory_alerts": "Advisory: {count} active simulated alert(s) affect the detected line(s). Consider allowing extra travel time.",
        "sign_advisory_clear": "Advisory: No simulated disruptions affect the detected line(s) in the sample network.",
        "sign_advisory_generic": "Advisory: Offline mode does not run image OCR on raw pixels. Gemini vision is disabled unless TRANSITLENS_ENABLE_GEMINI=1 and GEMINI_API_KEY are set.",
        "sign_fallback_warning": "Gemini vision request failed or timed out; returned offline fallback analysis.",
    },
    "hi": {
        "same_station": "आप पहले से ही {station} पर हैं। यात्रा की आवश्यकता नहीं है।",
        "route_summary": (
            "{origin} से {destination} के लिए {pref} मार्ग: {duration} मिनट, "
            "₹{fare}, {transfers} बदलाव।"
        ),
        "ride_step": "{origin} से {destination} तक {line} ({mode}) लें ({stops} स्टॉप, {duration} मिनट, ₹{fare})।",
        "ride_step_delay": " इसमें लगभग {delay} मिनट की अनुमानित देरी शामिल है।",
        "transfer_step": "{origin} पर {line} ({mode}) में बदलें (लगभग {wait} मिनट प्रतीक्षा), फिर {destination} तक जाएं ({stops} स्टॉप, {duration} मिनट, ₹{fare})।",
        "walk_step": "{origin} से {destination} तक पैदल चलें ({distance} कि.मी., {duration} मिनट, ₹0)।",
        "ask_plan_ok": "{origin} से {destination} तक {pref} नमूना मार्ग तैयार किया गया है।",
        "ask_need_origin": "गंतव्य {destination} मिला, कृपया शुरुआती स्टेशन भी बताएं। उदाहरण: \"Shivajinagar से {destination}\"।",
        "ask_need_destination": "शुरुआती स्टेशन {origin} मिला, कृपया गंतव्य भी बताएं। उदाहरण: \"{origin} से Swargate\"।",
        "ask_alerts": "नमूना पुणे नेटवर्क पर अभी {count} सक्रिय अनुमानित बाधा सूचनाएं हैं।",
        "ask_stations": "नमूना पुणे नेटवर्क में {count} स्टेशन, 2 मेट्रो लाइन, 3 बस कॉरिडोर और 2 पैदल संपर्क हैं।",
        "ask_unknown": "इस प्रश्न में दोनों स्टेशन नहीं मिले। कृपया नमूना पुणे नेटवर्क के दो स्टेशन बताएं।",
        "ask_no_route": "वर्तमान लाइन प्रतिबंधों के साथ {origin} से {destination} तक कोई मार्ग नहीं मिला।",
        "no_service": "इस नेटवर्क में {origin} से {destination} तक कोई मार्ग उपलब्ध नहीं है।",
        "sign_summary_found": "आपके साइन इनपुट से {lines} लाइन और {stations} स्टेशन संदर्भ पहचाने गए।",
        "sign_summary_none": "अपलोड किया गया साइन ऑफ़लाइन सत्यापित हो गया है। त्वरित खोज के लिए लाइन कोड या स्टेशन नाम का संकेत जोड़ें।",
        "sign_advisory_alerts": "सलाह: पहचानी गई लाइन पर {count} सक्रिय अनुमानित अलर्ट हैं। अतिरिक्त समय लेकर चलें।",
        "sign_advisory_clear": "सलाह: नमूना नेटवर्क में पहचानी गई लाइन पर कोई अनुमानित बाधा नहीं है।",
        "sign_advisory_generic": "सलाह: ऑफ़लाइन मोड कच्ची छवि पर OCR नहीं करता। Gemini Vision केवल TRANSITLENS_ENABLE_GEMINI=1 और GEMINI_API_KEY सेट होने पर सक्रिय होता है।",
        "sign_fallback_warning": "Gemini Vision अनुरोध विफल रहा या समय समाप्त हो गया; ऑफ़लाइन विश्लेषण दिखाया गया है।",
    },
    "mr": {
        "same_station": "तुम्ही आधीच {station} येथे आहात. प्रवासाची गरज नाही.",
        "route_summary": (
            "{origin} ते {destination} साठी {pref} मार्ग: {duration} मिनिटे, "
            "₹{fare}, {transfers} बदल."
        ),
        "ride_step": "{origin} पासून {destination} पर्यंत {line} ({mode}) घ्या ({stops} थांबे, {duration} मिनिटे, ₹{fare}).",
        "ride_step_delay": " यात सुमारे {delay} मिनिटांचा नमुना विलंब समाविष्ट आहे.",
        "transfer_step": "{origin} येथे {line} ({mode}) बदला (अंदाजे {wait} मिनिटे प्रतीक्षा), नंतर {destination} पर्यंत जा ({stops} थांबे, {duration} मिनिटे, ₹{fare}).",
        "walk_step": "{origin} ते {destination} चालत जा ({distance} कि.मी., {duration} मिनिटे, ₹0).",
        "ask_plan_ok": "{origin} ते {destination} साठी {pref} नमुना मार्ग तयार केला आहे.",
        "ask_need_origin": "{destination} हे गंतव्य सापडले, कृपया सुरुवातीचे स्थानक सांगा. उदाहरण: \"Shivajinagar ते {destination}\".",
        "ask_need_destination": "{origin} हे स्थानक सापडले, कृपया गंतव्य स्थानक सांगा. उदाहरण: \"{origin} ते Swargate\".",
        "ask_alerts": "नमुना पुणे नेटवर्कवर सध्या {count} सक्रिय नमुना व्यत्यय सूचना आहेत.",
        "ask_stations": "नमुना पुणे नेटवर्कमध्ये {count} स्थानके, 2 मेट्रो मार्गिका, 3 बस मार्ग आणि 2 पायी जोडण्या आहेत.",
        "ask_unknown": "या प्रश्नात दोन्ही स्थानके ओळखता आली नाहीत. कृपया नमुना पुणे नेटवर्कमधील सुरुवातीचे व गंतव्य स्थानक सांगा.",
        "ask_no_route": "सध्याच्या मार्गिका निर्बंधांमुळे {origin} ते {destination} दरम्यान मार्ग सापडला नाही.",
        "no_service": "या नेटवर्कमध्ये {origin} ते {destination} असा मार्ग उपलब्ध नाही.",
        "sign_summary_found": "तुमच्या बोर्ड इनपुटमधून {lines} मार्गिका आणि {stations} स्थानक संदर्भ ओळखले गेले.",
        "sign_summary_none": "अपलोड केलेला बोर्ड ऑफलाइन तपासला गेला आहे. अचूक शोधासाठी मार्गिका कोड किंवा स्थानकाचे नाव लिहा.",
        "sign_advisory_alerts": "सल्ला: ओळखलेल्या मार्गिकेवर {count} सक्रिय नमुना सूचना आहेत. अतिरिक्त वेळ ठेवून प्रवास करा.",
        "sign_advisory_clear": "सल्ला: नमुना नेटवर्कमध्ये ओळखलेल्या मार्गिकेवर कोणताही व्यत्यय नाही.",
        "sign_advisory_generic": "सल्ला: ऑफलाइन मोड प्रतिमेवर OCR करत नाही. Gemini Vision फक्त TRANSITLENS_ENABLE_GEMINI=1 आणि GEMINI_API_KEY सेट केल्यावर सुरू होते.",
        "sign_fallback_warning": "Gemini Vision विनंती अयशस्वी झाली किंवा वेळ संपली; ऑफलाइन विश्लेषण दाखवले आहे.",
    },
}


def t(lang: Language, key: str, **kwargs: object) -> str:
    """Format a localized template string."""
    table = STRINGS.get(lang, STRINGS["en"])
    template = table.get(key, STRINGS["en"][key])
    return template.format(**kwargs)


def pref_label(lang: Language, preference: Preference) -> str:
    return PREFERENCE_LABELS.get(lang, PREFERENCE_LABELS["en"])[preference]


def mode_label(lang: Language, mode: Mode) -> str:
    return MODE_LABELS.get(lang, MODE_LABELS["en"])[mode]
