"use strict";

const SVG_NS = "http://www.w3.org/2000/svg";

const TTS_LOCALE_MAP = {
  en: "en-IN",
  hi: "hi-IN",
  mr: "mr-IN",
};

const UI_TEXT = {
  en: {
    pageTitle: "TransitLens-AI — Pune Urban Mobility MVP",
    skipToContent: "Skip to main content",
    langSelectorLabel: "Language selector",
    mapAriaLabel: "Illustrative Pune multimodal transit network map",
    signPreviewAlt: "Uploaded transit sign preview",
    guidanceToolbarLabel: "Turn-by-turn voice guidance",
    subtitle: "Offline-first multimodal transit assistant (Pune sample network)",
    offlineBadge: "Offline Mode",
    geminiBadge: "Gemini Vision Active",
    sampleBadge: "Illustrative Sample Data",
    alertsTitle: "Simulated Service Alerts",
    showDetails: "Show details",
    hideDetails: "Hide details",
    plannerTitle: "Trip Planner",
    originLabel: "Origin",
    destinationLabel: "Destination",
    swapTitle: "Swap stations",
    swapLabel: "Swap",
    preferenceLabel: "Priority",
    prefFastest: "Fastest",
    prefTransfers: "Fewest transfers",
    prefFare: "Lowest fare",
    avoidLabel: "Avoid lines",
    includeDelays: "Factor in simulated delays",
    planButton: "Plan Route",
    askTitle: "Ask Assistant",
    askLabel: "Transit question",
    askPlaceholder: "Fastest route from Shivajinagar to Kothrud",
    askButton: "Ask",
    signTitle: "Analyze Transit Sign",
    signDesc: "Upload a route board or timetable photo (PNG/JPEG/WEBP, max 4 MB) and/or add a short hint.",
    signFileLabel: "Sign image (optional)",
    signHintLabel: "Text hint (line, platform, station)",
    signHintPlaceholder: "e.g. M2 Platform 2 towards Ramwadi",
    signButton: "Analyze Sign",
    mapTitle: "Interactive Transit Map",
    mapTip: "Click any station to alternate setting Origin and Destination.",
    oneWay: "One-way service",
    itineraryTitle: "Suggested Itinerary",
    emptyItinerary: "Choose an origin and destination to calculate a multimodal route.",
    kpiDuration: "Minutes",
    kpiFare: "Est. Fare",
    kpiTransfers: "Transfers",
    kpiDistance: "Distance",
    kpiCo2: "Est. CO2 Saved",
    footerNote: "Demo note: All routes, travel times, fares, and alerts are illustrative sample data for Pune and do not represent live MahaMetro or PMPML schedules.",
    suggestions: [
      "Fastest route from Shivajinagar to Kothrud",
      "Cheapest way from Deccan to Pune Station",
      "Direct route from Kothrud to Katraj",
      "Any delays or alerts right now?",
    ],
    sourceLabel: "Source",
    linesLabel: "Detected lines",
    stationsLabel: "Detected stations",
    platformLabel: "Platform",
    directionLabel: "Direction",
    dimensionsLabel: "Dimensions",
    noneDetected: "None",
    stopsLabel: "Stops",
    waitLabel: "wait",
    delayLabel: "delay",
    speakRoute: "Speak Route",
    stopSpeech: "Stop Voice",
    speakStep: "Speak",
    prevStep: "Prev step",
    nextStep: "Next step",
    stepCounterTemplate: "Step {current} of {total}",
    stepAnnounceTemplate: "Step {current} of {total}: {instruction}",
    ttsSpeaking: "Reading itinerary aloud...",
    ttsUnavailable: "Browser speech synthesis is unavailable; use screen-reader step navigation below.",
    ttsStopped: "Voice guidance stopped.",
    routeReadyAnnouncement: "Route updated: {summary}",
    languageChangedAnnouncement: "Interface language switched to English.",
    cameraOpenBtn: "Use Camera",
    cameraCaptureBtn: "Capture Photo",
    cameraStopBtn: "Close Camera",
    clearImageBtn: "Clear image",
    cameraVideoAriaLabel: "Live transit sign camera preview",
    cameraReadyStatus: "Camera active. Frame the transit sign and choose Capture Photo.",
    cameraCapturedStatus: "Photo captured from camera and ready to analyze.",
    cameraUnsupported: "Live camera capture is unavailable in this browser; upload a sign photo instead.",
    cameraInsecureContext: "Camera access requires HTTPS or localhost; upload a sign photo instead.",
    cameraPermissionDenied: "Camera permission was denied; allow camera access or upload a photo.",
    cameraNotFound: "No camera device was detected; upload a sign photo instead.",
    cameraStartFailed: "Unable to start camera preview; upload a sign photo instead.",
    cameraCaptureFailed: "Camera frame is not ready yet; wait a moment and try again.",
    unsupportedImageError: "Unsupported image type. Use PNG, JPEG, or WEBP.",
    imageTooLargeError: "Image exceeds the 4 MB limit. Choose a smaller photo or capture again.",
  },
  hi: {
    pageTitle: "TransitLens-AI — पुणे शहरी परिवहन सहायक MVP",
    skipToContent: "मुख्य सामग्री पर जाएं",
    langSelectorLabel: "भाषा चुनें",
    mapAriaLabel: "पुणे मल्टीमॉडल ट्रांज़िट नेटवर्क का नमूना मानचित्र",
    signPreviewAlt: "अपलोड किया गया ट्रांज़िट साइन पूर्वावलोकन",
    guidanceToolbarLabel: "क्रमवार ध्वनि मार्गदर्शन",
    subtitle: "ऑफ़लाइन-प्रथम मल्टीमॉडल ट्रांज़िट सहायक (पुणे नमूना नेटवर्क)",
    offlineBadge: "ऑफ़लाइन मोड",
    geminiBadge: "Gemini Vision सक्रिय",
    sampleBadge: "उदाहरण नमूना डेटा",
    alertsTitle: "अनुमानित सेवा अलर्ट",
    showDetails: "विवरण देखें",
    hideDetails: "विवरण छिपाएं",
    plannerTitle: "यात्रा योजनाकार",
    originLabel: "प्रस्थान स्टेशन",
    destinationLabel: "गंतव्य स्टेशन",
    swapTitle: "स्टेशन बदलें",
    swapLabel: "अदल-बदल",
    preferenceLabel: "प्राथमिकता",
    prefFastest: "सबसे तेज़",
    prefTransfers: "कम बदलाव",
    prefFare: "कम किराया",
    avoidLabel: "इन लाइनों से बचें",
    includeDelays: "अनुमानित देरी शामिल करें",
    planButton: "मार्ग खोजें",
    askTitle: "सहायक से पूछें",
    askLabel: "यात्रा प्रश्न",
    askPlaceholder: "शिवाजीनगर से कोथरूड सबसे तेज़ रास्ता",
    askButton: "पूछें",
    signTitle: "साइन बोर्ड विश्लेषण",
    signDesc: "रूट बोर्ड या समय-सारणी फ़ोटो अपलोड करें (PNG/JPEG/WEBP, अधिकतम 4 MB) या छोटा संकेत लिखें।",
    signFileLabel: "साइन छवि (वैकल्पिक)",
    signHintLabel: "टेक्स्ट संकेत (लाइन, प्लेटफॉर्म, स्टेशन)",
    signHintPlaceholder: "उदा. M2 Platform 2 towards Ramwadi",
    signButton: "विश्लेषण करें",
    mapTitle: "इंटरैक्टिव ट्रांज़िट मानचित्र",
    mapTip: "प्रस्थान और गंतव्य बदलने के लिए किसी भी स्टेशन पर क्लिक करें।",
    oneWay: "एकतरफ़ा सेवा",
    itineraryTitle: "सुझाई गई यात्रा",
    emptyItinerary: "मार्ग देखने के लिए प्रस्थान और गंतव्य चुनें।",
    kpiDuration: "मिनट",
    kpiFare: "अनुमानित किराया",
    kpiTransfers: "बदलाव",
    kpiDistance: "दूरी",
    kpiCo2: "बचाई गई CO2",
    footerNote: "डेमो नोट: सभी मार्ग, समय, किराए और अलर्ट पुणे का नमूना डेटा हैं और लाइव MahaMetro या PMPML समय-सारणी नहीं हैं।",
    suggestions: [
      "शिवाजीनगर से कोथरूड सबसे तेज़ रास्ता",
      "डेक्कन से पुणे स्टेशन सबसे सस्ता रास्ता",
      "कोथरूड से कात्रज सीधा रास्ता",
      "अभी कोई अलर्ट या देरी है क्या?",
    ],
    sourceLabel: "स्रोत",
    linesLabel: "पहचानी गई लाइनें",
    stationsLabel: "पहचाने गए स्टेशन",
    platformLabel: "प्लेटफॉर्म",
    directionLabel: "दिशा",
    dimensionsLabel: "आकार",
    noneDetected: "कोई नहीं",
    stopsLabel: "स्टॉप",
    waitLabel: "प्रतीक्षा",
    delayLabel: "देरी",
    speakRoute: "मार्ग सुनें",
    stopSpeech: "आवाज़ रोकें",
    speakStep: "सुनें",
    prevStep: "पिछला चरण",
    nextStep: "अगला चरण",
    stepCounterTemplate: "चरण {current} / {total}",
    stepAnnounceTemplate: "चरण {current} / {total}: {instruction}",
    ttsSpeaking: "यात्रा विवरण पढ़ा जा रहा है...",
    ttsUnavailable: "ब्राउज़र में वॉइस आउटपुट उपलब्ध नहीं है; नीचे स्क्रीन-रीडर चरण नेविगेशन का उपयोग करें।",
    ttsStopped: "ध्वनि मार्गदर्शन रोका गया।",
    routeReadyAnnouncement: "मार्ग तैयार है: {summary}",
    languageChangedAnnouncement: "इंटरफ़ेस भाषा हिंदी में बदल दी गई है।",
    cameraOpenBtn: "कैमरा खोलें",
    cameraCaptureBtn: "फ़ोटो खींचें",
    cameraStopBtn: "कैमरा बंद करें",
    clearImageBtn: "छवि हटाएं",
    cameraVideoAriaLabel: "ट्रांज़िट साइन लाइव कैमरा पूर्वावलोकन",
    cameraReadyStatus: "कैमरा सक्रिय है। साइन बोर्ड को फ़्रेम में लाएं और फ़ोटो खींचें चुनें।",
    cameraCapturedStatus: "कैमरे से फ़ोटो ली गई है और विश्लेषण के लिए तैयार है।",
    cameraUnsupported: "इस ब्राउज़र में लाइव कैमरा उपलब्ध नहीं है; कृपया फ़ोटो अपलोड करें।",
    cameraInsecureContext: "कैमरा उपयोग के लिए HTTPS या localhost आवश्यक है; कृपया फ़ोटो अपलोड करें।",
    cameraPermissionDenied: "कैमरा अनुमति अस्वीकार की गई; अनुमति दें या फ़ोटो अपलोड करें।",
    cameraNotFound: "कोई कैमरा डिवाइस नहीं मिला; कृपया फ़ोटो अपलोड करें।",
    cameraStartFailed: "कैमरा शुरू नहीं हो सका; कृपया फ़ोटो अपलोड करें।",
    cameraCaptureFailed: "कैमरा फ़्रेम अभी तैयार नहीं है; कृपया क्षण भर रुककर फिर प्रयास करें।",
    unsupportedImageError: "असमर्थित छवि प्रारूप। कृपया PNG, JPEG या WEBP चुनें।",
    imageTooLargeError: "छवि 4 MB सीमा से बड़ी है। कृपया छोटी फ़ोटो चुनें या फिर से खींचें।",
  },
  mr: {
    pageTitle: "TransitLens-AI — पुणे शहरी प्रवास सहाय्यक MVP",
    skipToContent: "मुख्य मजकुरावर जा",
    langSelectorLabel: "भाषा निवडा",
    mapAriaLabel: "पुणे मल्टीमॉडल ट्रान्झिट नेटवर्कचा नमुना नकाशा",
    signPreviewAlt: "अपलोड केलेल्या दिशाफलकाचे पूर्वावलोकन",
    guidanceToolbarLabel: "टप्प्याटप्प्याने आवाज मार्गदर्शन",
    subtitle: "ऑफलाइन-प्रथम मल्टीमॉडल प्रवास सहाय्यक (पुणे नमुना नेटवर्क)",
    offlineBadge: "ऑफलाइन मोड",
    geminiBadge: "Gemini Vision सक्रिय",
    sampleBadge: "नमुना डेटा",
    alertsTitle: "नमुना सेवा सूचना",
    showDetails: "तपशील पहा",
    hideDetails: "तपशील लपवा",
    plannerTitle: "प्रवास नियोजक",
    originLabel: "सुरुवातीचे स्थानक",
    destinationLabel: "गंतव्य स्थानक",
    swapTitle: "स्थानके बदला",
    swapLabel: "बदला",
    preferenceLabel: "प्राधान्य",
    prefFastest: "सर्वात जलद",
    prefTransfers: "कमी बदल",
    prefFare: "कमी भाडे",
    avoidLabel: "टाळायच्या मार्गिका",
    includeDelays: "नमुना विलंब विचारात घ्या",
    planButton: "मार्ग शोधा",
    askTitle: "सहाय्यकाला विचारा",
    askLabel: "प्रवास प्रश्न",
    askPlaceholder: "शिवाजीनगर ते कोथरूड सर्वात जलद मार्ग",
    askButton: "विचारा",
    signTitle: "दिशाफलक विश्लेषण",
    signDesc: "मार्ग फलक किंवा वेळापत्रकाचा फोटो अपलोड करा (PNG/JPEG/WEBP, कमाल 4 MB) किंवा छोटा संकेत लिहा.",
    signFileLabel: "फोटो (ऐच्छिक)",
    signHintLabel: "मजकूर संकेत (मार्गिका, फलाट, स्थानक)",
    signHintPlaceholder: "उदा. M2 Platform 2 towards Ramwadi",
    signButton: "विश्लेषण करा",
    mapTitle: "इंटरअ‍ॅक्टिव्ह ट्रान्झिट नकाशा",
    mapTip: "सुरुवात व गंतव्य निवडण्यासाठी कोणत्याही स्थानकावर क्लिक करा.",
    oneWay: "एकेरी सेवा",
    itineraryTitle: "सुचवलेला मार्ग",
    emptyItinerary: "मार्ग पाहण्यासाठी सुरुवातीचे व गंतव्य स्थानक निवडा.",
    kpiDuration: "मिनिटे",
    kpiFare: "अंदाजे भाडे",
    kpiTransfers: "बदल",
    kpiDistance: "अंतर",
    kpiCo2: "वाचवलेला CO2",
    footerNote: "डेमो सूचना: सर्व मार्ग, वेळा, भाडे आणि सूचना हा पुणे नमुना डेटा आहे; हा थेट MahaMetro किंवा PMPML डेटा नाही.",
    suggestions: [
      "शिवाजीनगर ते कोथरूड सर्वात जलद मार्ग",
      "डेक्कन ते पुणे स्टेशन सर्वात स्वस्त मार्ग",
      "कोथरूड ते कात्रज थेट मार्ग",
      "सध्या काही विलंब किंवा सूचना आहेत का?",
    ],
    sourceLabel: "स्रोत",
    linesLabel: "ओळखलेल्या मार्गिका",
    stationsLabel: "ओळखलेली स्थानके",
    platformLabel: "फलाट",
    directionLabel: "दिशा",
    dimensionsLabel: "आकार",
    noneDetected: "काही नाही",
    stopsLabel: "थांबे",
    waitLabel: "प्रतीक्षा",
    delayLabel: "विलंब",
    speakRoute: "मार्ग ऐका",
    stopSpeech: "आवाज थांबवा",
    speakStep: "ऐका",
    prevStep: "मागील टप्पा",
    nextStep: "पुढील टप्पा",
    stepCounterTemplate: "टप्पा {current} / {total}",
    stepAnnounceTemplate: "टप्पा {current} / {total}: {instruction}",
    ttsSpeaking: "प्रवासाचा तपशील वाचून दाखवत आहे...",
    ttsUnavailable: "ब्राउझरमध्ये आवाज वाचन उपलब्ध नाही; खालील स्क्रीन-रीडर टप्पा नियंत्रण वापरा.",
    ttsStopped: "आवाज मार्गदर्शन थांबवले आहे.",
    routeReadyAnnouncement: "मार्ग अद्ययावत झाला: {summary}",
    languageChangedAnnouncement: "भाषा मराठीवर बदलली आहे.",
    cameraOpenBtn: "कॅमेरा वापरा",
    cameraCaptureBtn: "फोटो घ्या",
    cameraStopBtn: "कॅमेरा बंद करा",
    clearImageBtn: "फोटो काढा",
    cameraVideoAriaLabel: "दिशाफलक थेट कॅमेरा पूर्वावलोकन",
    cameraReadyStatus: "कॅमेरा सुरू आहे. दिशाफलक फ्रेममध्ये आणा आणि फोटो घ्या निवडा.",
    cameraCapturedStatus: "कॅमेऱ्यातून फोटो घेतला आहे आणि विश्लेषणासाठी तयार आहे.",
    cameraUnsupported: "या ब्राउझरमध्ये थेट कॅमेरा उपलब्ध नाही; कृपया फोटो अपलोड करा.",
    cameraInsecureContext: "कॅमेरा वापरण्यासाठी HTTPS किंवा localhost आवश्यक आहे; कृपया फोटो अपलोड करा.",
    cameraPermissionDenied: "कॅमेरा परवानगी नाकारली आहे; परवानगी द्या किंवा फोटो अपलोड करा.",
    cameraNotFound: "कॅमेरा आढळला नाही; कृपया फोटो अपलोड करा.",
    cameraStartFailed: "कॅमेरा सुरू होऊ शकला नाही; कृपया फोटो अपलोड करा.",
    cameraCaptureFailed: "कॅमेरा फ्रेम अद्याप तयार नाही; थोडा वेळ थांबून पुन्हा प्रयत्न करा.",
    unsupportedImageError: "असमर्थित फोटो प्रकार. कृपया PNG, JPEG किंवा WEBP वापरा.",
    imageTooLargeError: "फोटो 4 MB मर्यादेपेक्षा मोठा आहे. लहान फोटो निवडा किंवा पुन्हा घ्या.",
  },
};

const ALLOWED_IMAGE_TYPES = new Set(["image/png", "image/jpeg", "image/webp"]);
const MAX_SIGN_IMAGE_BYTES = 4 * 1024 * 1024;

function getCameraCapability(env = {}) {
  const isSecureContext = Object.prototype.hasOwnProperty.call(env, "isSecureContext")
    ? env.isSecureContext
    : (typeof window !== "undefined" ? window.isSecureContext : true);
  if (isSecureContext === false) {
    return { supported: false, reason: "insecure_context" };
  }
  const mediaDevices = Object.prototype.hasOwnProperty.call(env, "mediaDevices")
    ? env.mediaDevices
    : (typeof navigator !== "undefined" ? navigator.mediaDevices : null);
  if (!mediaDevices || typeof mediaDevices.getUserMedia !== "function") {
    return { supported: false, reason: "unsupported" };
  }
  return { supported: true, reason: "ok" };
}

function computeCaptureDimensions(videoWidth, videoHeight, maxDimension = 1600) {
  if (!Number.isFinite(videoWidth) || !Number.isFinite(videoHeight) || videoWidth <= 0 || videoHeight <= 0) {
    return { width: 0, height: 0 };
  }
  const limit = Number.isFinite(maxDimension) && maxDimension > 0 ? maxDimension : 1600;
  const longest = Math.max(videoWidth, videoHeight);
  const scale = longest > limit ? limit / longest : 1;
  return {
    width: Math.max(1, Math.round(videoWidth * scale)),
    height: Math.max(1, Math.round(videoHeight * scale)),
  };
}

function resolveSelectedSignFile(inputFiles, capturedFile, allowedTypes = ALLOWED_IMAGE_TYPES, maxBytes = MAX_SIGN_IMAGE_BYTES) {
  const file = capturedFile || (inputFiles && inputFiles[0]) || null;
  if (!file) {
    return { file: null, valid: true, errorKey: null };
  }
  if (!allowedTypes.has(file.type)) {
    return { file: null, valid: false, errorKey: "unsupportedImageError" };
  }
  if (typeof file.size === "number" && file.size > maxBytes) {
    return { file: null, valid: false, errorKey: "imageTooLargeError" };
  }
  return { file, valid: true, errorKey: null };
}

const state = {
  lang: "en",
  preference: "fastest",
  catalog: null,
  alerts: [],
  activePlan: null,
  activeStepIndex: 0,
  isSpeaking: false,
  speechToken: 0,
  avoidLines: new Set(),
  clickTargetsOrigin: true,
  previewUrl: null,
  capturedSignFile: null,
  cameraStream: null,
  cameraStatusKey: "",
  geminiEnabled: false,
};

const els = typeof document !== "undefined" ? {
  srAnnouncer: document.getElementById("sr-announcer"),
  modeBadge: document.getElementById("mode-badge"),
  alertBanner: document.getElementById("alert-banner"),
  alertList: document.getElementById("alert-list"),
  toggleAlertsBtn: document.getElementById("toggle-alerts-btn"),
  originSelect: document.getElementById("origin-select"),
  destinationSelect: document.getElementById("destination-select"),
  swapBtn: document.getElementById("swap-btn"),
  avoidLinesBox: document.getElementById("avoid-lines-box"),
  disruptionsToggle: document.getElementById("disruptions-toggle"),
  planForm: document.getElementById("plan-form"),
  askForm: document.getElementById("ask-form"),
  askInput: document.getElementById("ask-input"),
  askSuggestions: document.getElementById("ask-suggestions"),
  askOutput: document.getElementById("ask-output"),
  signForm: document.getElementById("sign-form"),
  signFile: document.getElementById("sign-file"),
  cameraOpenBtn: document.getElementById("camera-open-btn"),
  signClearBtn: document.getElementById("sign-clear-btn"),
  cameraPanel: document.getElementById("camera-panel"),
  cameraVideo: document.getElementById("camera-video"),
  cameraCaptureBtn: document.getElementById("camera-capture-btn"),
  cameraStopBtn: document.getElementById("camera-stop-btn"),
  cameraStatus: document.getElementById("camera-status"),
  signHint: document.getElementById("sign-hint"),
  signPreviewWrap: document.getElementById("sign-preview-wrap"),
  signPreviewImg: document.getElementById("sign-preview-img"),
  signOutput: document.getElementById("sign-output"),
  mapSvg: document.getElementById("transit-map"),
  mapTooltip: document.getElementById("map-tooltip"),
  mapLegend: document.getElementById("map-legend"),
  planError: document.getElementById("plan-error"),
  planEmpty: document.getElementById("plan-empty"),
  planResult: document.getElementById("plan-result"),
  routeMetaPill: document.getElementById("route-meta-pill"),
  planSummary: document.getElementById("plan-summary"),
  kpiDuration: document.getElementById("kpi-duration"),
  kpiFare: document.getElementById("kpi-fare"),
  kpiTransfers: document.getElementById("kpi-transfers"),
  kpiDistance: document.getElementById("kpi-distance"),
  kpiCo2: document.getElementById("kpi-co2"),
  routeAlerts: document.getElementById("route-alerts"),
  guidanceToolbar: document.getElementById("guidance-toolbar"),
  ttsToggleBtn: document.getElementById("tts-toggle-btn"),
  ttsStatus: document.getElementById("tts-status"),
  stepPrevBtn: document.getElementById("step-prev-btn"),
  stepNextBtn: document.getElementById("step-next-btn"),
  stepCounter: document.getElementById("step-counter"),
  stepList: document.getElementById("step-list"),
} : {};

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function svgEl(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    node.setAttribute(k, String(v));
  }
  return node;
}

function formatTemplate(template, vars) {
  return String(template).replace(/\{(\w+)\}/g, (_, key) =>
    Object.prototype.hasOwnProperty.call(vars, key) ? String(vars[key]) : ""
  );
}

function clampStepIndex(index, totalSteps) {
  if (!Number.isFinite(totalSteps) || totalSteps <= 0) return 0;
  return Math.max(0, Math.min(Math.trunc(index), totalSteps - 1));
}

function selectPreferredVoice(voices, lang) {
  if (!Array.isArray(voices) || !voices.length) return null;
  const targetLocale = (TTS_LOCALE_MAP[lang] || "en-IN").toLowerCase();
  const baseLang = (lang || "en").toLowerCase();
  const exact = voices.find((v) => String(v.lang || "").toLowerCase() === targetLocale);
  if (exact) return exact;
  const prefix = voices.find((v) => String(v.lang || "").toLowerCase().startsWith(baseLang));
  return prefix || null;
}

function buildItinerarySpeechText(plan, lang) {
  if (!plan) return "";
  const dict = UI_TEXT[lang] || UI_TEXT.en;
  const parts = [plan.summary];
  const steps = Array.isArray(plan.steps) ? plan.steps : [];
  steps.forEach((step, idx) => {
    parts.push(
      formatTemplate(dict.stepAnnounceTemplate, {
        current: idx + 1,
        total: steps.length,
        instruction: step.instruction,
      })
    );
  });
  return parts.join(" ");
}

function announceToScreenReader(message) {
  if (!els.srAnnouncer || !message) return;
  els.srAnnouncer.textContent = "";
  window.setTimeout(() => {
    els.srAnnouncer.textContent = message;
  }, 20);
}

function stopSpeech(announce = false) {
  state.speechToken += 1;
  const synth = typeof window !== "undefined" ? window.speechSynthesis : null;
  if (synth && typeof synth.cancel === "function") {
    synth.cancel();
  }
  state.isSpeaking = false;
  updateTtsControls();
  if (announce && els.ttsStatus) {
    const dict = UI_TEXT[state.lang] || UI_TEXT.en;
    els.ttsStatus.textContent = dict.ttsStopped;
    els.ttsStatus.hidden = false;
  }
}

function speakText(text) {
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  const synth = typeof window !== "undefined" ? window.speechSynthesis : null;
  if (!synth || typeof SpeechSynthesisUtterance === "undefined") {
    state.isSpeaking = false;
    updateTtsControls();
    if (els.ttsStatus) {
      els.ttsStatus.textContent = dict.ttsUnavailable;
      els.ttsStatus.hidden = false;
    }
    announceToScreenReader(text);
    return false;
  }

  state.speechToken += 1;
  const myToken = state.speechToken;
  synth.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = TTS_LOCALE_MAP[state.lang] || "en-IN";
  const voices = typeof synth.getVoices === "function" ? synth.getVoices() : [];
  const preferredVoice = selectPreferredVoice(voices, state.lang);
  if (preferredVoice) {
    utterance.voice = preferredVoice;
  }

  utterance.onend = () => {
    if (state.speechToken !== myToken) return;
    state.isSpeaking = false;
    updateTtsControls();
    if (els.ttsStatus) els.ttsStatus.hidden = true;
  };
  utterance.onerror = () => {
    if (state.speechToken !== myToken) return;
    state.isSpeaking = false;
    updateTtsControls();
    if (els.ttsStatus) els.ttsStatus.hidden = true;
  };

  state.isSpeaking = true;
  updateTtsControls();
  if (els.ttsStatus) {
    els.ttsStatus.textContent = dict.ttsSpeaking;
    els.ttsStatus.hidden = false;
  }
  synth.speak(utterance);
  return true;
}

function updateTtsControls() {
  if (!els.ttsToggleBtn) return;
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  els.ttsToggleBtn.textContent = state.isSpeaking ? dict.stopSpeech : dict.speakRoute;
  els.ttsToggleBtn.setAttribute("aria-pressed", String(state.isSpeaking));
  const hasPlan = Boolean(state.activePlan);
  els.ttsToggleBtn.disabled = !hasPlan;
}

function updateStepNavigation(announceStep = false) {
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  const steps = state.activePlan && Array.isArray(state.activePlan.steps) ? state.activePlan.steps : [];
  const total = steps.length;

  if (!els.guidanceToolbar) return;
  els.guidanceToolbar.hidden = !state.activePlan;
  if (!total) {
    if (els.stepPrevBtn) els.stepPrevBtn.disabled = true;
    if (els.stepNextBtn) els.stepNextBtn.disabled = true;
    if (els.stepCounter) els.stepCounter.textContent = "";
    return;
  }

  state.activeStepIndex = clampStepIndex(state.activeStepIndex, total);
  els.stepPrevBtn.disabled = state.activeStepIndex <= 0;
  els.stepNextBtn.disabled = state.activeStepIndex >= total - 1;
  els.stepCounter.textContent = formatTemplate(dict.stepCounterTemplate, {
    current: state.activeStepIndex + 1,
    total,
  });

  const items = els.stepList.querySelectorAll(".step-item");
  items.forEach((item, idx) => {
    const active = idx === state.activeStepIndex;
    item.classList.toggle("is-active", active);
    if (active) {
      item.setAttribute("aria-current", "step");
      if (announceStep && typeof item.scrollIntoView === "function") {
        item.scrollIntoView({ block: "nearest", behavior: "smooth" });
      }
    } else {
      item.removeAttribute("aria-current");
    }
  });

  if (announceStep) {
    const currentStep = steps[state.activeStepIndex];
    announceToScreenReader(
      formatTemplate(dict.stepAnnounceTemplate, {
        current: state.activeStepIndex + 1,
        total,
        instruction: currentStep.instruction,
      })
    );
  }
}

function applyLocale() {
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  document.documentElement.lang = state.lang;
  if (dict.pageTitle) document.title = dict.pageTitle;

  for (const node of document.querySelectorAll("[data-i18n]")) {
    const key = node.getAttribute("data-i18n");
    if (dict[key]) node.textContent = dict[key];
  }
  for (const node of document.querySelectorAll("[data-i18n-title]")) {
    const key = node.getAttribute("data-i18n-title");
    if (dict[key]) node.title = dict[key];
  }
  for (const node of document.querySelectorAll("[data-i18n-aria-label]")) {
    const key = node.getAttribute("data-i18n-aria-label");
    if (dict[key]) node.setAttribute("aria-label", dict[key]);
  }
  for (const node of document.querySelectorAll("[data-i18n-alt]")) {
    const key = node.getAttribute("data-i18n-alt");
    if (dict[key]) node.setAttribute("alt", dict[key]);
  }

  els.askInput.placeholder = dict.askPlaceholder;
  els.signHint.placeholder = dict.signHintPlaceholder;
  els.modeBadge.textContent = state.geminiEnabled ? dict.geminiBadge : dict.offlineBadge;
  els.modeBadge.className = state.geminiEnabled ? "badge badge-gemini" : "badge badge-offline";
  els.toggleAlertsBtn.textContent = els.alertList.hidden ? dict.showDetails : dict.hideDetails;
  if (els.cameraStatus && state.cameraStatusKey) {
    els.cameraStatus.textContent = dict[state.cameraStatusKey] || "";
  }
  updateTtsControls();
  updateStepNavigation(false);

  clearNode(els.askSuggestions);
  for (const sample of dict.suggestions) {
    const btn = el("button", "suggestion-btn", sample);
    btn.type = "button";
    btn.addEventListener("click", () => {
      els.askInput.value = sample;
      submitAsk();
    });
    els.askSuggestions.appendChild(btn);
  }
}

async function fetchJson(url, options) {
  const res = await fetch(url, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return body;
}

async function loadHealth() {
  try {
    const health = await fetchJson("/health");
    state.geminiEnabled = Boolean(health.gemini_enabled);
    applyLocale();
  } catch {
    state.geminiEnabled = false;
  }
}

async function loadNetworkAndAlerts() {
  try {
    const includeDisruptions = els.disruptionsToggle.checked;
    const [catalog, alertsData] = await Promise.all([
      fetchJson(`/api/v1/stations?lang=${state.lang}&include_disruptions=${includeDisruptions}`),
      fetchJson(`/api/v1/alerts?lang=${state.lang}`),
    ]);
    state.catalog = catalog;
    state.alerts = alertsData.alerts || [];
    renderControls();
    renderAlerts();
    renderMap();
  } catch (err) {
    showPlanError(err.message || "Failed to load transit network data.");
  }
}

function selectEndpoints(catalog, origin, destination) {
  const ids = new Set(catalog.stations.map((s) => s.id));
  if (ids.has(origin) && ids.has(destination)) return [origin, destination];
  if (catalog.sample_data) return ["shivajinagar", "kothrud"];
  // Start with a real segment in its served direction, even if the first stop is a terminus.
  const first = catalog.edges[0];
  return first ? [first.source, first.target] : ["", ""];
}

function renderControls() {
  if (!state.catalog) return;
  const [origin, destination] = selectEndpoints(
    state.catalog, els.originSelect.value, els.destinationSelect.value
  );

  clearNode(els.originSelect);
  clearNode(els.destinationSelect);
  for (const st of state.catalog.stations) {
    const optA = el("option", "", st.name);
    optA.value = st.id;
    const optB = el("option", "", st.name);
    optB.value = st.id;
    els.originSelect.appendChild(optA);
    els.destinationSelect.appendChild(optB);
  }
  els.originSelect.value = origin;
  els.destinationSelect.value = destination;

  clearNode(els.avoidLinesBox);
  clearNode(els.mapLegend);
  for (const line of state.catalog.lines) {
    const legItem = el("span", "legend-item");
    const legLine = el("span", "legend-line");
    if (line.mode === "walk") {
      legLine.style.backgroundColor = "transparent";
      legLine.style.height = "0";
      legLine.style.borderTop = "2px dashed #64748b";
    } else {
      legLine.style.backgroundColor = line.color;
    }
    legItem.appendChild(legLine);
    legItem.appendChild(el("span", "", line.code));
    els.mapLegend.appendChild(legItem);

    if (line.mode === "walk") continue;
    const chip = el("label", "avoid-chip");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = line.id;
    cb.checked = state.avoidLines.has(line.id);
    cb.addEventListener("change", () => {
      if (cb.checked) state.avoidLines.add(line.id);
      else state.avoidLines.delete(line.id);
    });
    const dot = el("span", "line-swatch");
    dot.style.backgroundColor = line.color;
    chip.append(cb, dot, el("span", "", line.code));
    els.avoidLinesBox.appendChild(chip);
  }
  if (state.catalog.edges.some((edge) => edge.reverse_duration_min === null)) {
    els.mapLegend.appendChild(el("span", "legend-item", "→ " + UI_TEXT[state.lang].oneWay));
  }
}

function renderAlerts() {
  if (!state.alerts.length) {
    els.alertBanner.hidden = true;
    return;
  }
  els.alertBanner.hidden = false;
  clearNode(els.alertList);
  for (const alert of state.alerts) {
    const item = el("div", "alert-item");
    const head = el("strong", "", `[${alert.line_code}] ${alert.title}`);
    const desc = el("div", "", alert.description);
    item.append(head, desc);
    els.alertList.appendChild(item);
  }
}

function offsetParallelEdge(a, b, lineIndex) {
  if (lineIndex === 0) return { x1: a.x, y1: a.y, x2: b.x, y2: b.y };
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const len = Math.hypot(dx, dy) || 1;
  const shift = lineIndex % 2 === 1 ? 5 * Math.ceil(lineIndex / 2) : -5 * Math.ceil(lineIndex / 2);
  const nx = (-dy / len) * shift;
  const ny = (dx / len) * shift;
  return { x1: a.x + nx, y1: a.y + ny, x2: b.x + nx, y2: b.y + ny };
}

function oneWayArrowTransform({ x1, y1, x2, y2 }) {
  const angle = Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI;
  return `translate(${(x1 + x2) / 2} ${(y1 + y2) / 2}) rotate(${angle})`;
}

function renderMap() {
  if (!state.catalog) return;
  clearNode(els.mapSvg);

  const byId = Object.fromEntries(state.catalog.stations.map((s) => [s.id, s]));
  const hasRoute = Boolean(state.activePlan && state.activePlan.path_segments.length);
  const activeEdges = new Set();
  if (hasRoute) {
    for (const seg of state.activePlan.path_segments) {
      activeEdges.add(`${seg.line_id}|${seg.source}|${seg.target}`);
      activeEdges.add(`${seg.line_id}|${seg.target}|${seg.source}`);
    }
  }

  // Group parallel lines between the same pair so overlapping lines separate slightly.
  const pairCounts = new Map();
  const baseGroup = svgEl("g", { class: "layer-edges" });
  const activeGroup = svgEl("g", { class: "layer-active" });

  for (const edge of state.catalog.edges) {
    const a = byId[edge.source];
    const b = byId[edge.target];
    if (!a || !b) continue;
    const pairKey = [edge.source, edge.target].sort().join(":");
    const idx = pairCounts.get(pairKey) || 0;
    pairCounts.set(pairKey, idx + 1);
    const coords = offsetParallelEdge(a, b, idx);
    const edgeKey = `${edge.line_id}|${edge.source}|${edge.target}`;
    const isActive = activeEdges.has(edgeKey);

    const edgeClasses = ["map-edge"];
    if (hasRoute && !isActive) edgeClasses.push("dimmed");
    if (edge.mode === "walk") edgeClasses.push("walk-edge");
    else if (edge.disrupted) edgeClasses.push("disrupted");

    const baseAttrs = {
      x1: coords.x1,
      y1: coords.y1,
      x2: coords.x2,
      y2: coords.y2,
      stroke: edge.color,
      "stroke-width": edge.mode === "walk" ? 2.5 : 4.5,
      class: edgeClasses.join(" "),
    };
    baseGroup.appendChild(svgEl("line", baseAttrs));

    if (isActive) {
      activeGroup.appendChild(
        svgEl("line", {
          x1: coords.x1,
          y1: coords.y1,
          x2: coords.x2,
          y2: coords.y2,
          stroke: "#ffffff",
          "stroke-width": 10,
          class: "map-edge-active",
        })
      );
      activeGroup.appendChild(
        svgEl("line", {
          x1: coords.x1,
          y1: coords.y1,
          x2: coords.x2,
          y2: coords.y2,
          stroke: edge.color,
          "stroke-width": edge.mode === "walk" ? 3.5 : 6,
          "stroke-dasharray": edge.mode === "walk" ? "6 4" : edge.disrupted ? "7 5" : "none",
          class: "map-edge-active",
        })
      );
    }

    if (edge.reverse_duration_min === null) {
      const arrow = svgEl("path", {
        d: "M -6 -7 L 5 0 L -6 7",
        transform: oneWayArrowTransform(coords),
        fill: "none",
        stroke: edge.color,
        "stroke-width": 3.5,
        class: hasRoute && !isActive ? "map-edge dimmed" : "map-edge",
      });
      const title = svgEl("title");
      title.textContent = `${edge.line_code} · ${a.name} → ${b.name}`;
      arrow.appendChild(title);
      (isActive ? activeGroup : baseGroup).appendChild(arrow);
    }
  }

  els.mapSvg.append(baseGroup, activeGroup);

  const activeStations = new Set(state.activePlan ? state.activePlan.path_station_ids : []);
  const originId = state.activePlan ? state.activePlan.origin.id : els.originSelect.value;
  const destId = state.activePlan ? state.activePlan.destination.id : els.destinationSelect.value;
  const nodesGroup = svgEl("g", { class: "layer-nodes" });

  for (const station of state.catalog.stations) {
    const isOrigin = station.id === originId;
    const isDest = station.id === destId;
    const onPath = activeStations.has(station.id);
    const isHub = station.lines.filter((l) => l !== "WALK").length > 1;
    const g = svgEl("g", { class: "station-node", tabindex: 0, role: "button", "aria-label": station.name });

    const radius = isOrigin || isDest ? 9 : isHub ? 6.5 : 5;
    const strokeColor = isOrigin ? "#16a34a" : isDest ? "#e11d48" : onPath ? "#0f172a" : "#334155";
    const fillColor = isOrigin ? "#dcfce7" : isDest ? "#ffe4e6" : "#ffffff";

    g.appendChild(
      svgEl("circle", {
        cx: station.x,
        cy: station.y,
        r: radius,
        fill: fillColor,
        stroke: strokeColor,
        "stroke-width": isOrigin || isDest ? 3.5 : 2.2,
        opacity: hasRoute && !onPath && !isOrigin && !isDest ? 0.5 : 1,
      })
    );

    if (isOrigin || isDest) {
      const marker = svgEl("text", {
        x: station.x,
        y: station.y + 3.5,
        "text-anchor": "middle",
        "font-size": 8.5,
        "font-weight": 800,
        fill: isOrigin ? "#166534" : "#9f1239",
      });
      marker.textContent = isOrigin ? "A" : "B";
      g.appendChild(marker);
    }

    const labelY = station.y > 410 ? station.y - 12 : station.y + (isOrigin || isDest ? 21 : 17);
    const text = svgEl("text", {
      x: station.x,
      y: labelY,
      "text-anchor": "middle",
      class: "station-label",
      opacity: hasRoute && !onPath && !isOrigin && !isDest ? 0.55 : 1,
    });
    text.textContent = station.name.replace(/\s*\([^)]*\)/, "");
    g.appendChild(text);

    const handleSelect = () => {
      if (state.clickTargetsOrigin) {
        els.originSelect.value = station.id;
      } else {
        els.destinationSelect.value = station.id;
      }
      state.clickTargetsOrigin = !state.clickTargetsOrigin;
      submitPlan();
    };
    g.addEventListener("click", handleSelect);
    g.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        handleSelect();
      }
    });

    g.addEventListener("mouseenter", () => {
      const rect = els.mapSvg.getBoundingClientRect();
      const maxLeft = Math.max(8, rect.width - 170);
      els.mapTooltip.textContent = `${station.name} • ${station.lines.join(", ")}`;
      els.mapTooltip.style.left = `${Math.max(8, Math.min((station.x / 820) * rect.width - 50, maxLeft))}px`;
      els.mapTooltip.style.top = `${Math.max((station.y / 500) * rect.height - 38, 8)}px`;
      els.mapTooltip.hidden = false;
    });
    g.addEventListener("mouseleave", () => {
      els.mapTooltip.hidden = true;
    });

    nodesGroup.appendChild(g);
  }

  els.mapSvg.appendChild(nodesGroup);
}

function renderPlan(plan) {
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  stopSpeech(false);
  if (els.ttsStatus) els.ttsStatus.hidden = true;
  state.activePlan = plan;
  state.activeStepIndex = 0;
  els.planError.hidden = true;
  els.planEmpty.hidden = true;
  els.planResult.hidden = false;

  els.routeMetaPill.hidden = false;
  els.routeMetaPill.textContent = `${plan.total_duration_min} min • ₹${plan.total_fare_inr}`;
  els.planSummary.textContent = plan.summary;
  els.kpiDuration.textContent = `${plan.total_duration_min}`;
  els.kpiFare.textContent = `₹${plan.total_fare_inr}`;
  els.kpiTransfers.textContent = `${plan.transfers}`;
  els.kpiDistance.textContent = `${plan.total_distance_km} km`;
  els.kpiCo2.textContent = `${plan.estimated_co2_saved_g} g`;

  clearNode(els.routeAlerts);
  if (plan.active_alerts && plan.active_alerts.length) {
    els.routeAlerts.hidden = false;
    for (const alert of plan.active_alerts) {
      const box = el("div", "alert-item");
      box.append(el("strong", "", `[${alert.line_code}] ${alert.title}: `), el("span", "", alert.description));
      els.routeAlerts.appendChild(box);
    }
  } else {
    els.routeAlerts.hidden = true;
  }

  clearNode(els.stepList);
  plan.steps.forEach((step, idx) => {
    const li = el("li", "step-item");
    const pill = el("span", "line-pill", step.line_code || step.mode.toUpperCase());
    pill.style.backgroundColor = step.line_color || "#475569";

    const body = el("div", "step-body");
    body.appendChild(el("div", "", step.instruction));

    const metaParts = [`${dict.stopsLabel}: ${step.stops.join(" → ")}`];
    if (step.wait_min > 0) metaParts.push(`${dict.waitLabel}: ~${step.wait_min} min`);
    if (step.delay_min > 0) metaParts.push(`${dict.delayLabel}: +${step.delay_min} min`);
    body.appendChild(el("div", "step-stops", metaParts.join(" • ")));

    const speakStepBtn = el("button", "step-speak-btn", dict.speakStep);
    speakStepBtn.type = "button";
    speakStepBtn.setAttribute(
      "aria-label",
      formatTemplate(dict.stepAnnounceTemplate, {
        current: idx + 1,
        total: plan.steps.length,
        instruction: step.instruction,
      })
    );
    speakStepBtn.addEventListener("click", () => {
      state.activeStepIndex = idx;
      updateStepNavigation(false);
      speakText(
        formatTemplate(dict.stepAnnounceTemplate, {
          current: idx + 1,
          total: plan.steps.length,
          instruction: step.instruction,
        })
      );
    });

    li.append(pill, body, speakStepBtn);
    els.stepList.appendChild(li);
  });

  updateTtsControls();
  updateStepNavigation(false);
  announceToScreenReader(formatTemplate(dict.routeReadyAnnouncement, { summary: plan.summary }));
  renderMap();
}

function showPlanError(message) {
  stopSpeech(false);
  state.activePlan = null;
  state.activeStepIndex = 0;
  els.planEmpty.hidden = true;
  els.planResult.hidden = true;
  els.routeMetaPill.hidden = true;
  els.planError.textContent = message;
  els.planError.hidden = false;
  announceToScreenReader(message);
  updateTtsControls();
  updateStepNavigation(false);
  renderMap();
}

async function submitPlan() {
  try {
    const plan = await fetchJson("/api/v1/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        origin: els.originSelect.value,
        destination: els.destinationSelect.value,
        preference: state.preference,
        language: state.lang,
        avoid_lines: Array.from(state.avoidLines),
        include_disruptions: els.disruptionsToggle.checked,
      }),
    });
    renderPlan(plan);
  } catch (err) {
    showPlanError(err.message);
  }
}

async function submitAsk() {
  const query = els.askInput.value.trim();
  if (!query) return;
  try {
    const data = await fetchJson("/api/v1/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        language: state.lang,
        include_disruptions: els.disruptionsToggle.checked,
      }),
    });
    clearNode(els.askOutput);
    els.askOutput.hidden = false;
    els.askOutput.appendChild(el("strong", "", data.explanation));
    if (data.plan) {
      els.originSelect.value = data.plan.origin.id;
      els.destinationSelect.value = data.plan.destination.id;
      if (data.plan.preference) {
        state.preference = data.plan.preference;
        for (const b of document.querySelectorAll(".seg-btn")) {
          const active = b.getAttribute("data-pref") === state.preference;
          b.classList.toggle("active", active);
          b.setAttribute("aria-checked", String(active));
          b.setAttribute("tabindex", active ? "0" : "-1");
        }
      }
      renderPlan(data.plan);
    } else if (data.intent === "plan_trip" && data.parsed_origin && data.parsed_destination) {
      els.originSelect.value = data.parsed_origin;
      els.destinationSelect.value = data.parsed_destination;
      showPlanError(data.explanation);
    } else if (data.alerts && data.alerts.length) {
      const list = el("ul", "kv-list");
      for (const a of data.alerts) {
        list.appendChild(el("li", "", `[${a.line_code}] ${a.title}`));
      }
      els.askOutput.appendChild(list);
    }
  } catch (err) {
    clearNode(els.askOutput);
    els.askOutput.hidden = false;
    els.askOutput.appendChild(el("div", "error-box", err.message));
  }
}

function setCameraStatus(statusKey, announce = false) {
  state.cameraStatusKey = statusKey || "";
  if (!els.cameraStatus) return;
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  const msg = statusKey ? (dict[statusKey] || "") : "";
  els.cameraStatus.textContent = msg;
  els.cameraStatus.hidden = !msg;
  if (announce && msg) announceToScreenReader(msg);
}

function showSignPreview(blobOrFile) {
  if (state.previewUrl) {
    URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = null;
  }
  state.previewUrl = URL.createObjectURL(blobOrFile);
  els.signPreviewImg.src = state.previewUrl;
  els.signPreviewWrap.hidden = false;
  if (els.signClearBtn) els.signClearBtn.hidden = false;
}

function clearSignSelection() {
  if (state.previewUrl) {
    URL.revokeObjectURL(state.previewUrl);
    state.previewUrl = null;
  }
  state.capturedSignFile = null;
  if (els.signFile) els.signFile.value = "";
  if (els.signPreviewImg) els.signPreviewImg.removeAttribute("src");
  if (els.signPreviewWrap) els.signPreviewWrap.hidden = true;
  if (els.signClearBtn) els.signClearBtn.hidden = true;
  setCameraStatus("");
}

function stopCameraStream(clearStatus = false) {
  if (state.cameraStream) {
    for (const track of state.cameraStream.getTracks()) {
      track.stop();
    }
    state.cameraStream = null;
  }
  if (els.cameraVideo) els.cameraVideo.srcObject = null;
  if (els.cameraPanel) els.cameraPanel.hidden = true;
  if (els.cameraOpenBtn) els.cameraOpenBtn.setAttribute("aria-expanded", "false");
  if (clearStatus) setCameraStatus("");
}

async function openCamera() {
  const capability = getCameraCapability();
  if (!capability.supported) {
    setCameraStatus(
      capability.reason === "insecure_context" ? "cameraInsecureContext" : "cameraUnsupported",
      true
    );
    return;
  }
  stopCameraStream(false);
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    });
    state.cameraStream = stream;
    if (els.cameraVideo) {
      els.cameraVideo.srcObject = stream;
      if (typeof els.cameraVideo.play === "function") {
        await els.cameraVideo.play().catch(() => {});
      }
    }
    if (els.cameraPanel) els.cameraPanel.hidden = false;
    if (els.cameraOpenBtn) els.cameraOpenBtn.setAttribute("aria-expanded", "true");
    setCameraStatus("cameraReadyStatus", true);
  } catch (err) {
    const name = err && err.name ? String(err.name) : "";
    let statusKey = "cameraStartFailed";
    if (name === "NotAllowedError" || name === "PermissionDeniedError" || name === "SecurityError") {
      statusKey = "cameraPermissionDenied";
    } else if (name === "NotFoundError" || name === "DevicesNotFoundError") {
      statusKey = "cameraNotFound";
    }
    stopCameraStream(false);
    setCameraStatus(statusKey, true);
  }
}

function captureCameraFrame() {
  const video = els.cameraVideo;
  const dims = video
    ? computeCaptureDimensions(video.videoWidth, video.videoHeight, 1600)
    : { width: 0, height: 0 };
  if (!dims.width || !dims.height) {
    setCameraStatus("cameraCaptureFailed", true);
    return;
  }
  const canvas = document.createElement("canvas");
  canvas.width = dims.width;
  canvas.height = dims.height;
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    setCameraStatus("cameraCaptureFailed", true);
    return;
  }
  ctx.drawImage(video, 0, 0, dims.width, dims.height);
  canvas.toBlob(
    (blob) => {
      if (!blob) {
        setCameraStatus("cameraCaptureFailed", true);
        return;
      }
      if (blob.size > MAX_SIGN_IMAGE_BYTES) {
        setCameraStatus("imageTooLargeError", true);
        return;
      }
      const captured = typeof File === "function"
        ? new File([blob], "transit-sign-capture.jpg", { type: "image/jpeg" })
        : Object.assign(blob, { name: "transit-sign-capture.jpg" });
      if (els.signFile) els.signFile.value = "";
      state.capturedSignFile = captured;
      showSignPreview(captured);
      stopCameraStream(false);
      setCameraStatus("cameraCapturedStatus", true);
    },
    "image/jpeg",
    0.9
  );
}

async function submitSign() {
  const dict = UI_TEXT[state.lang] || UI_TEXT.en;
  const formData = new FormData();
  const selection = resolveSelectedSignFile(els.signFile && els.signFile.files, state.capturedSignFile);
  if (!selection.valid) {
    clearNode(els.signOutput);
    els.signOutput.hidden = false;
    els.signOutput.appendChild(el("div", "error-box", dict[selection.errorKey] || dict.unsupportedImageError));
    return;
  }
  if (selection.file) {
    formData.append("image", selection.file, selection.file.name || "transit-sign.jpg");
  }
  formData.append("hint", els.signHint.value.trim());
  formData.append("language", state.lang);

  try {
    const data = await fetchJson("/api/v1/analyze-sign", {
      method: "POST",
      body: formData,
    });
    clearNode(els.signOutput);
    els.signOutput.hidden = false;
    els.signOutput.appendChild(el("strong", "", data.summary));
    els.signOutput.appendChild(el("p", "muted", data.advisory));

    const list = el("ul", "kv-list");
    list.appendChild(el("li", "", `${dict.sourceLabel}: ${data.source}`));
    list.appendChild(el("li", "", `${dict.linesLabel}: ${data.detected_lines.length ? data.detected_lines.join(", ") : dict.noneDetected}`));
    list.appendChild(el("li", "", `${dict.stationsLabel}: ${data.detected_stations.length ? data.detected_stations.join(", ") : dict.noneDetected}`));
    if (data.platform_hint) list.appendChild(el("li", "", `${dict.platformLabel}: ${data.platform_hint}`));
    if (data.direction_hint) list.appendChild(el("li", "", `${dict.directionLabel}: ${data.direction_hint}`));
    if (data.image_dimensions) list.appendChild(el("li", "", `${dict.dimensionsLabel}: ${data.image_dimensions}`));
    els.signOutput.appendChild(list);

    for (const w of data.warnings || []) {
      els.signOutput.appendChild(el("p", "warning-text", w));
    }
  } catch (err) {
    clearNode(els.signOutput);
    els.signOutput.hidden = false;
    els.signOutput.appendChild(el("div", "error-box", err.message));
  }
}

function wireEvents() {
  for (const btn of document.querySelectorAll(".lang-btn")) {
    btn.addEventListener("click", async () => {
      stopSpeech(false);
      state.lang = btn.getAttribute("data-lang");
      for (const b of document.querySelectorAll(".lang-btn")) {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      }
      applyLocale();
      const dict = UI_TEXT[state.lang] || UI_TEXT.en;
      announceToScreenReader(dict.languageChangedAnnouncement);
      await loadNetworkAndAlerts();
      if (state.activePlan || !els.planError.hidden) {
        await submitPlan();
      }
    });
  }

  const prefBtns = Array.from(document.querySelectorAll(".seg-btn"));
  const selectPrefButton = (btn) => {
    state.preference = btn.getAttribute("data-pref");
    for (const b of prefBtns) {
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-checked", String(active));
      b.setAttribute("tabindex", active ? "0" : "-1");
    }
    if (state.activePlan) submitPlan();
  };

  prefBtns.forEach((btn, idx) => {
    btn.addEventListener("click", () => selectPrefButton(btn));
    btn.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowRight" || ev.key === "ArrowDown") {
        ev.preventDefault();
        const nextBtn = prefBtns[(idx + 1) % prefBtns.length];
        nextBtn.focus();
        selectPrefButton(nextBtn);
      } else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") {
        ev.preventDefault();
        const prevBtn = prefBtns[(idx - 1 + prefBtns.length) % prefBtns.length];
        prevBtn.focus();
        selectPrefButton(prevBtn);
      }
    });
  });

  if (els.ttsToggleBtn) {
    els.ttsToggleBtn.addEventListener("click", () => {
      if (!state.activePlan) return;
      if (state.isSpeaking) {
        stopSpeech(true);
      } else {
        speakText(buildItinerarySpeechText(state.activePlan, state.lang));
      }
    });
  }

  if (els.stepPrevBtn) {
    els.stepPrevBtn.addEventListener("click", () => {
      state.activeStepIndex -= 1;
      updateStepNavigation(true);
    });
  }

  if (els.stepNextBtn) {
    els.stepNextBtn.addEventListener("click", () => {
      state.activeStepIndex += 1;
      updateStepNavigation(true);
    });
  }

  els.swapBtn.addEventListener("click", () => {
    const tmp = els.originSelect.value;
    els.originSelect.value = els.destinationSelect.value;
    els.destinationSelect.value = tmp;
    submitPlan();
  });

  els.toggleAlertsBtn.addEventListener("click", () => {
    els.alertList.hidden = !els.alertList.hidden;
    const dict = UI_TEXT[state.lang] || UI_TEXT.en;
    els.toggleAlertsBtn.textContent = els.alertList.hidden ? dict.showDetails : dict.hideDetails;
  });

  els.disruptionsToggle.addEventListener("change", async () => {
    await loadNetworkAndAlerts();
    if (state.activePlan) await submitPlan();
  });

  els.planForm.addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitPlan();
  });

  els.askForm.addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitAsk();
  });

  els.signForm.addEventListener("submit", (ev) => {
    ev.preventDefault();
    submitSign();
  });

  els.signFile.addEventListener("change", () => {
    state.capturedSignFile = null;
    stopCameraStream(true);
    const file = els.signFile.files && els.signFile.files[0];
    if (!file || !ALLOWED_IMAGE_TYPES.has(file.type)) {
      if (state.previewUrl) {
        URL.revokeObjectURL(state.previewUrl);
        state.previewUrl = null;
      }
      els.signPreviewWrap.hidden = true;
      if (els.signClearBtn) els.signClearBtn.hidden = true;
      return;
    }
    showSignPreview(file);
  });

  if (els.cameraOpenBtn) {
    els.cameraOpenBtn.addEventListener("click", () => {
      if (state.cameraStream) {
        stopCameraStream(true);
      } else {
        openCamera();
      }
    });
  }

  if (els.cameraCaptureBtn) {
    els.cameraCaptureBtn.addEventListener("click", () => {
      captureCameraFrame();
    });
  }

  if (els.cameraStopBtn) {
    els.cameraStopBtn.addEventListener("click", () => {
      stopCameraStream(true);
    });
  }

  if (els.signClearBtn) {
    els.signClearBtn.addEventListener("click", () => {
      clearSignSelection();
    });
  }

  if (typeof window !== "undefined") {
    window.addEventListener("pagehide", () => stopCameraStream(false));
  }
}

async function init() {
  wireEvents();
  applyLocale();
  await loadHealth();
  await loadNetworkAndAlerts();
  await submitPlan();
}

if (typeof document !== "undefined" && typeof window !== "undefined") {
  init();
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    MAX_SIGN_IMAGE_BYTES,
    TTS_LOCALE_MAP,
    UI_TEXT,
    buildItinerarySpeechText,
    clampStepIndex,
    computeCaptureDimensions,
    formatTemplate,
    getCameraCapability,
    oneWayArrowTransform,
    resolveSelectedSignFile,
    selectEndpoints,
    selectPreferredVoice,
  };
}
