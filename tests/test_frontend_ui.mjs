import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

const {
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
} = require(path.join(repoRoot, "src/transitlens/static/app.js"));

const indexHtml = fs.readFileSync(
  path.join(repoRoot, "src/transitlens/static/index.html"),
  "utf-8"
);

function extractAttributeKeys(html, attrName) {
  const regex = new RegExp(`${attrName}="([^"]+)"`, "g");
  const keys = new Set();
  let match;
  while ((match = regex.exec(html)) !== null) {
    keys.add(match[1]);
  }
  return [...keys];
}

test("UI_TEXT dictionaries have identical key sets across en, hi, and mr", () => {
  const enKeys = Object.keys(UI_TEXT.en).sort();
  const hiKeys = Object.keys(UI_TEXT.hi).sort();
  const mrKeys = Object.keys(UI_TEXT.mr).sort();

  assert.deepEqual(hiKeys, enKeys);
  assert.deepEqual(mrKeys, enKeys);

  for (const lang of ["en", "hi", "mr"]) {
    for (const key of enKeys) {
      const value = UI_TEXT[lang][key];
      if (Array.isArray(value)) {
        assert.ok(value.length > 0, `${lang}.${key} array must be non-empty`);
      } else {
        assert.equal(typeof value, "string", `${lang}.${key} must be a string`);
        assert.ok(value.trim().length > 0, `${lang}.${key} must be non-empty`);
      }
    }
  }
});

test("every data-i18n* key referenced in index.html exists in en, hi, and mr", () => {
  const attrs = [
    "data-i18n",
    "data-i18n-title",
    "data-i18n-aria-label",
    "data-i18n-alt",
  ];
  const referenced = new Set(attrs.flatMap((attr) => extractAttributeKeys(indexHtml, attr)));
  assert.ok(referenced.size > 0);

  for (const key of referenced) {
    for (const lang of ["en", "hi", "mr"]) {
      assert.ok(
        Object.prototype.hasOwnProperty.call(UI_TEXT[lang], key),
        `Missing UI_TEXT.${lang}.${key} referenced by index.html`
      );
    }
  }
});

test("TTS locale mapping and voice selection prefer Indian regional locales", () => {
  assert.deepEqual(TTS_LOCALE_MAP, {
    en: "en-IN",
    hi: "hi-IN",
    mr: "mr-IN",
  });

  const voices = [
    { name: "English US", lang: "en-US" },
    { name: "English India", lang: "en-IN" },
    { name: "Marathi Fallback", lang: "mr" },
    { name: "Marathi India", lang: "mr-IN" },
    { name: "Hindi Generic", lang: "hi" },
  ];

  assert.equal(selectPreferredVoice(voices, "mr").name, "Marathi India");
  assert.equal(selectPreferredVoice(voices, "en").name, "English India");
  assert.equal(selectPreferredVoice(voices, "hi").name, "Hindi Generic");
  assert.equal(selectPreferredVoice([{ name: "French", lang: "fr-FR" }], "mr"), null);
  assert.equal(selectPreferredVoice([], "en"), null);
});

test("buildItinerarySpeechText formats localized summary and numbered steps", () => {
  const plan = {
    summary: "पुणे स्टेशन ते स्वारगेट मार्ग: 12 मिनिटे.",
    steps: [
      { instruction: "पुणे स्टेशन पासून सिविल कोर्ट पर्यंत मेट्रो घ्या." },
      { instruction: "सिविल कोर्ट येथे M1 बदला." },
    ],
  };

  const mrSpeech = buildItinerarySpeechText(plan, "mr");
  assert.ok(mrSpeech.includes(plan.summary));
  assert.ok(mrSpeech.includes("टप्पा 1 / 2:"));
  assert.ok(mrSpeech.includes("टप्पा 2 / 2:"));
  assert.equal(buildItinerarySpeechText(null, "en"), "");
});

test("clampStepIndex and formatTemplate handle edge cases cleanly", () => {
  assert.equal(clampStepIndex(-5, 3), 0);
  assert.equal(clampStepIndex(1, 3), 1);
  assert.equal(clampStepIndex(99, 3), 2);
  assert.equal(clampStepIndex(2, 0), 0);
  assert.equal(formatTemplate("Step {current} of {total}", { current: 2, total: 4 }), "Step 2 of 4");
});

test("imported networks start on a served segment and preserve explicit selections", () => {
  const catalog = {
    sample_data: false,
    stations: [{ id: "a" }, { id: "b" }, { id: "c" }],
    edges: [{ source: "c", target: "b", reverse_duration_min: null }],
  };
  assert.deepEqual(selectEndpoints(catalog, "", ""), ["c", "b"]);
  assert.deepEqual(selectEndpoints(catalog, "shivajinagar", "kothrud"), ["c", "b"]);
  assert.deepEqual(selectEndpoints(catalog, "b", "c"), ["b", "c"]);
  assert.deepEqual(selectEndpoints(catalog, "a", "a"), ["a", "a"]);
});

test("Pune keeps its original default journey", () => {
  const sample = { sample_data: true, stations: [{ id: "shivajinagar" }, { id: "kothrud" }] };
  assert.deepEqual(selectEndpoints(sample, "", ""), ["shivajinagar", "kothrud"]);
});

test("one-way arrows sit at the midpoint and point toward the target", () => {
  assert.equal(oneWayArrowTransform({ x1: 10, y1: 15, x2: 30, y2: 15 }), "translate(20 15) rotate(0)");
  assert.equal(oneWayArrowTransform({ x1: 30, y1: 15, x2: 10, y2: 15 }), "translate(20 15) rotate(180)");
  assert.equal(oneWayArrowTransform({ x1: 10, y1: 35, x2: 10, y2: 15 }), "translate(10 25) rotate(-90)");
});

test("camera capability detection checks secure context and getUserMedia", () => {
  assert.deepEqual(
    getCameraCapability({ isSecureContext: false, mediaDevices: { getUserMedia() {} } }),
    { supported: false, reason: "insecure_context" }
  );
  assert.deepEqual(
    getCameraCapability({ isSecureContext: true, mediaDevices: null }),
    { supported: false, reason: "unsupported" }
  );
  assert.deepEqual(
    getCameraCapability({ isSecureContext: true, mediaDevices: { getUserMedia() {} } }),
    { supported: true, reason: "ok" }
  );
});

test("computeCaptureDimensions bounds large frames and preserves aspect ratio", () => {
  assert.deepEqual(computeCaptureDimensions(0, 720), { width: 0, height: 0 });
  assert.deepEqual(computeCaptureDimensions(1280, 720, 1600), { width: 1280, height: 720 });
  assert.deepEqual(computeCaptureDimensions(3200, 1600, 1600), { width: 1600, height: 800 });
  assert.deepEqual(computeCaptureDimensions(1080, 2400, 1200), { width: 540, height: 1200 });
});

test("resolveSelectedSignFile prefers camera capture and enforces MIME and size caps", () => {
  const uploaded = { name: "board.png", type: "image/png", size: 512 };
  const captured = { name: "transit-sign-capture.jpg", type: "image/jpeg", size: 1024 };

  assert.deepEqual(resolveSelectedSignFile([], null), { file: null, valid: true, errorKey: null });
  assert.equal(resolveSelectedSignFile([uploaded], captured).file, captured);
  assert.equal(resolveSelectedSignFile([uploaded], null).file, uploaded);

  const badType = { name: "doc.pdf", type: "application/pdf", size: 100 };
  assert.deepEqual(resolveSelectedSignFile([badType], null), {
    file: null,
    valid: false,
    errorKey: "unsupportedImageError",
  });

  const oversized = { name: "huge.jpg", type: "image/jpeg", size: MAX_SIGN_IMAGE_BYTES + 1 };
  assert.deepEqual(resolveSelectedSignFile([], oversized), {
    file: null,
    valid: false,
    errorKey: "imageTooLargeError",
  });
});
