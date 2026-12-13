/* Bilingual lookup tables.
 *
 * Strings live in ./locales/es.json and ./en.json. Add a locale by adding a
 * JSON file and listing it in SUPPORTED. User data (titles, tags, formats) is
 * never translated here.
 */

const SUPPORTED = ["es", "en"];
const STORAGE_KEY = "mediaorg.locale";
const DEFAULT_LOCALE = "es";

let current = DEFAULT_LOCALE;
let messages = {};
const listeners = new Set();

function readSavedLocale() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return SUPPORTED.includes(saved) ? saved : DEFAULT_LOCALE;
  } catch {
    return DEFAULT_LOCALE;
  }
}

function writeSavedLocale(locale) {
  try {
    localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    /* storage may be unavailable; the UI still works for this session */
  }
}

function interpolate(template, params) {
  return template.replace(/\{(\w+)\}/g, (match, name) => {
    if (Object.prototype.hasOwnProperty.call(params, name)) {
      return String(params[name]);
    }
    return match;
  });
}

export function getLocale() {
  return current;
}

export function getSupportedLocales() {
  return [...SUPPORTED];
}

export function savedLocale() {
  return readSavedLocale();
}

export function t(key, params = {}) {
  const value = messages[key];
  if (typeof value !== "string") {
    console.warn(`Missing i18n key: ${key}`);
    return key;
  }
  return interpolate(value, params);
}

export function applyStaticTranslations(root = document) {
  root.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  root.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.setAttribute("placeholder", t(element.dataset.i18nPlaceholder));
  });
  root.querySelectorAll("[data-i18n-title]").forEach((element) => {
    element.setAttribute("title", t(element.dataset.i18nTitle));
  });
  root.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
  });
  document.title = t("app.title");
}

export async function loadLocale(locale, { persist = true } = {}) {
  const next = SUPPORTED.includes(locale) ? locale : DEFAULT_LOCALE;
  const response = await fetch(`/static/locales/${next}.json`, { cache: "no-cache" });
  if (!response.ok) {
    throw new Error(`Could not load locale ${next}`);
  }
  messages = await response.json();
  current = next;
  document.documentElement.lang = next;
  if (persist) {
    writeSavedLocale(next);
  }
  applyStaticTranslations();
  listeners.forEach((listener) => listener(next));
}

export function onLocaleChange(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
