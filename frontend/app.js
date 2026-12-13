import {
  applyStaticTranslations,
  getLocale,
  loadLocale,
  onLocaleChange,
  savedLocale,
  t,
} from "./i18n.js";

const DEFAULT_CONFIG = {
  // Fallback only: the authoritative limits come from GET /api/config.
  tag_max_length: 25,
  format_max_length: 50,
  max_tags_per_item: 50,
  release_year_min: 1000,
  release_year_max: 2100,
};

const COMPLETIONS = ["yes", "no", "started", "abandoned"];
const COLUMN_DEFS = [
  { key: "name", always: true, labelKey: "columns.name" },
  { key: "author", always: true, labelKey: "columns.author" },
  { key: "format", always: true, labelKey: "columns.format" },
  { key: "completion", always: true, labelKey: "columns.completion" },
  { key: "editorial", always: false, labelKey: "columns.editorial", default: true },
  { key: "release_year", always: false, labelKey: "columns.release_year", default: true },
  { key: "worth_revisiting", always: false, labelKey: "columns.worth_revisiting", default: false },
  { key: "tags", always: false, labelKey: "columns.tags", default: true },
  { key: "got_from", always: false, labelKey: "columns.got_from", default: true },
  { key: "isbn", always: false, labelKey: "columns.isbn", default: false },
  { key: "created_at", always: false, labelKey: "columns.created_at", default: false },
];
const OPTIONAL_COLUMNS = COLUMN_DEFS.filter((column) => !column.always);
const COLUMN_STORAGE_KEY = "mediaorg.columns";
const LAST_FORMAT_KEY = "mediaorg.lastFormat";

const EDIT_ICON = `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>`;
const DELETE_ICON = `<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>`;

const elements = {
  languageToggle: document.getElementById("language-toggle"),
  addButton: document.getElementById("add-item-button"),
  searchInput: document.getElementById("search-input"),
  formatFilter: document.getElementById("format-filter"),
  completionFilter: document.getElementById("completion-filter"),
  clearFilters: document.getElementById("clear-filters"),
  tagFilterMenu: document.getElementById("tag-filter-menu"),
  tagFilterSummary: document.getElementById("tag-filter-summary"),
  tagFilterSearch: document.getElementById("tag-filter-search"),
  tagFilterOptions: document.getElementById("tag-filter-options"),
  resultCount: document.getElementById("result-count"),
  columnToggles: document.getElementById("column-toggles"),
  errorBanner: document.getElementById("error-banner"),
  itemsTable: document.getElementById("items-table"),
  itemsHead: document.getElementById("items-head"),
  itemsBody: document.getElementById("items-body"),
  tableWrap: document.querySelector(".table-wrap"),
  cards: document.getElementById("cards"),
  emptyState: document.getElementById("empty-state"),
  itemDialog: document.getElementById("item-dialog"),
  itemDialogTitle: document.getElementById("item-dialog-title"),
  itemForm: document.getElementById("item-form"),
  formError: document.getElementById("form-error"),
  fieldName: document.getElementById("field-name"),
  fieldAuthor: document.getElementById("field-author"),
  fieldEditorial: document.getElementById("field-editorial"),
  fieldReleaseYear: document.getElementById("field-release-year"),
  fieldFormat: document.getElementById("field-format"),
  formatOptions: document.getElementById("format-options"),
  fieldCompletion: document.getElementById("field-completion"),
  fieldWorth: document.getElementById("field-worth-revisiting"),
  fieldGotFrom: document.getElementById("field-got-from"),
  gotFromOptions: document.getElementById("got-from-options"),
  fieldIsbn: document.getElementById("field-isbn"),
  tagInput: document.getElementById("tag-input"),
  tagAdd: document.getElementById("tag-add"),
  selectedTags: document.getElementById("selected-tags"),
  tagSuggestions: document.getElementById("tag-suggestions"),
  tagCounter: document.getElementById("tag-counter"),
  tagError: document.getElementById("tag-error"),
  saveButton: document.getElementById("save-button"),
  duplicateDialog: document.getElementById("duplicate-dialog"),
  duplicateList: document.getElementById("duplicate-list"),
  saveAnywayButton: document.getElementById("save-anyway-button"),
  confirmDialog: document.getElementById("confirm-dialog"),
  confirmMessage: document.getElementById("confirm-message"),
  confirmDeleteButton: document.getElementById("confirm-delete-button"),
  toast: document.getElementById("toast"),
};

const state = {
  config: { ...DEFAULT_CONFIG },
  items: [],
  total: 0,
  formats: [],
  tags: [],
  gotFrom: [],
  filters: { q: "", formatId: "", completion: "", tagIds: [] },
  tagFilterQuery: "",
  columns: loadColumns(),
  editingId: null,
  formTags: [],
  pendingForce: false,
  duplicateCandidates: [],
  confirmItem: null,
  tagOptions: [],
  activeSuggestion: -1,
  tagRequestId: 0,
  tagTimer: null,
  searchTimer: null,
  toastTimer: null,
};

class ApiError extends Error {
  constructor(status, error) {
    super(error?.code || "generic");
    this.status = status;
    this.error = error || { code: "generic" };
  }
}

function normalize(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

function tagMax() {
  return state.config.tag_max_length || DEFAULT_CONFIG.tag_max_length;
}

function loadColumns() {
  const defaults = {};
  for (const column of OPTIONAL_COLUMNS) {
    defaults[column.key] = Boolean(column.default);
  }
  try {
    const saved = JSON.parse(localStorage.getItem(COLUMN_STORAGE_KEY) || "{}");
    for (const column of OPTIONAL_COLUMNS) {
      if (typeof saved[column.key] === "boolean") {
        defaults[column.key] = saved[column.key];
      }
    }
  } catch {
    /* ignore malformed preferences */
  }
  return defaults;
}

function saveColumns() {
  try {
    localStorage.setItem(COLUMN_STORAGE_KEY, JSON.stringify(state.columns));
  } catch {
    /* ignore unavailable storage */
  }
}

function rememberLastFormat(format) {
  try {
    localStorage.setItem(LAST_FORMAT_KEY, format);
  } catch {
    /* ignore unavailable storage */
  }
}

function lastFormat() {
  try {
    return localStorage.getItem(LAST_FORMAT_KEY) || "";
  } catch {
    return "";
  }
}

async function api(path, options = {}) {
  const config = { ...options, headers: { ...(options.headers || {}) } };
  if (config.body && typeof config.body !== "string") {
    config.body = JSON.stringify(config.body);
    config.headers["Content-Type"] = "application/json";
  }
  let response;
  try {
    response = await fetch(path, config);
  } catch {
    throw new ApiError(0, { code: "network" });
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, data?.error || { code: "generic" });
  }
  return data;
}

function errorText(code, params = {}) {
  const key = `errors.${code}`;
  const message = t(key, params);
  return message === key ? t("errors.generic") : message;
}

function showBanner(message) {
  elements.errorBanner.textContent = message;
  elements.errorBanner.classList.remove("hidden");
}

function hideBanner() {
  elements.errorBanner.classList.add("hidden");
  elements.errorBanner.textContent = "";
}

function showToast(message) {
  clearTimeout(state.toastTimer);
  elements.toast.textContent = message;
  elements.toast.classList.remove("hidden");
  state.toastTimer = setTimeout(() => {
    elements.toast.classList.add("hidden");
  }, 2600);
}

function hasFilters() {
  return Boolean(
    state.filters.q ||
      state.filters.formatId ||
      state.filters.completion ||
      state.filters.tagIds.length,
  );
}

function applyConfigToUi() {
  const max = tagMax();
  elements.tagInput.maxLength = max;
  elements.fieldFormat.maxLength = state.config.format_max_length;
  elements.fieldReleaseYear.min = String(state.config.release_year_min);
  elements.fieldReleaseYear.max = String(state.config.release_year_max);
  updateTagCounter();
}

function updateLanguageToggle() {
  const isSpanish = getLocale() === "es";
  elements.languageToggle.textContent = isSpanish ? "EN" : "ES";
  const key = isSpanish ? "language.to_english" : "language.to_spanish";
  elements.languageToggle.dataset.i18nAriaLabel = key;
  elements.languageToggle.setAttribute("aria-label", t(key));
}

async function toggleLanguage() {
  const next = getLocale() === "es" ? "en" : "es";
  try {
    await loadLocale(next);
  } catch {
    showBanner(t("errors.generic"));
  }
}

function populateFormatFilter() {
  const current = state.filters.formatId || elements.formatFilter.value;
  elements.formatFilter.replaceChildren();
  const all = document.createElement("option");
  all.value = "";
  all.textContent = t("common.all");
  elements.formatFilter.append(all);
  for (const format of state.formats) {
    const option = document.createElement("option");
    option.value = String(format.id);
    option.textContent = format.name;
    elements.formatFilter.append(option);
  }
  elements.formatFilter.value = state.formats.some((format) => String(format.id) === current)
    ? current
    : "";
  state.filters.formatId = elements.formatFilter.value;
}

function populateCompletionFilter() {
  const current = state.filters.completion || elements.completionFilter.value;
  elements.completionFilter.replaceChildren();
  const all = document.createElement("option");
  all.value = "";
  all.textContent = t("common.all");
  elements.completionFilter.append(all);
  for (const code of COMPLETIONS) {
    const option = document.createElement("option");
    option.value = code;
    option.textContent = t(`completion.${code}`);
    elements.completionFilter.append(option);
  }
  elements.completionFilter.value = COMPLETIONS.includes(current) ? current : "";
  state.filters.completion = elements.completionFilter.value;
}

function populateFormSelects() {
  const completionValue = COMPLETIONS.includes(elements.fieldCompletion.value)
    ? elements.fieldCompletion.value
    : "no";
  elements.fieldCompletion.replaceChildren();
  for (const code of COMPLETIONS) {
    const option = document.createElement("option");
    option.value = code;
    option.textContent = t(`completion.${code}`);
    elements.fieldCompletion.append(option);
  }
  elements.fieldCompletion.value = completionValue;

  const worthValue = ["", "yes", "no"].includes(elements.fieldWorth.value)
    ? elements.fieldWorth.value
    : "";
  elements.fieldWorth.replaceChildren();
  for (const [value, labelKey] of [
    ["", "common.unset"],
    ["yes", "common.yes"],
    ["no", "common.no"],
  ]) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = t(labelKey);
    elements.fieldWorth.append(option);
  }
  elements.fieldWorth.value = worthValue;

  elements.formatOptions.replaceChildren();
  for (const format of state.formats) {
    const option = document.createElement("option");
    option.value = format.name;
    elements.formatOptions.append(option);
  }

  elements.gotFromOptions.replaceChildren();
  for (const value of state.gotFrom) {
    const option = document.createElement("option");
    option.value = value;
    elements.gotFromOptions.append(option);
  }
}

async function refreshLookups() {
  const [formats, tags, gotFrom] = await Promise.all([
    api("/api/formats?limit=1000"),
    api("/api/tags?limit=1000"),
    api("/api/got-from?limit=200"),
  ]);
  state.formats = formats;
  state.tags = tags;
  state.gotFrom = gotFrom.values;
  populateFormatFilter();
  populateFormSelects();
  renderTagFilter();
}

async function refreshItems() {
  const params = new URLSearchParams();
  if (state.filters.q) params.set("q", state.filters.q);
  if (state.filters.formatId) params.set("format_id", state.filters.formatId);
  if (state.filters.completion) params.set("completion", state.filters.completion);
  for (const id of state.filters.tagIds) params.append("tag_id", String(id));
  params.set("limit", "1000");

  elements.resultCount.textContent = t("list.loading");
  try {
    const data = await api(`/api/items?${params.toString()}`);
    state.items = data.items;
    state.total = data.total;
    hideBanner();
    renderTable();
  } catch (error) {
    showBanner(error instanceof ApiError && error.error.code === "network"
      ? t("errors.network")
      : t("errors.load_failed"));
  }
}

function updateResultCount() {
  elements.resultCount.textContent =
    state.total === 1
      ? t("list.count_one", { count: state.total })
      : t("list.count_other", { count: state.total });
}

function makeTagChip(name, { removable = false } = {}) {
  const chip = document.createElement("span");
  chip.className = "tag";
  const label = document.createElement("span");
  label.textContent = name;
  chip.append(label);
  if (removable) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tag-remove";
    button.setAttribute("aria-label", t("tags.remove", { name }));
    button.title = t("tags.remove", { name });
    button.textContent = "×";
    button.addEventListener("click", () => removeTag(name));
    chip.append(button);
  }
  return chip;
}

function tagsCell(tags) {
  const wrapper = document.createElement("div");
  wrapper.className = "tags";
  if (!tags.length) {
    wrapper.textContent = t("common.unset");
    return wrapper;
  }
  for (const tag of tags) {
    wrapper.append(makeTagChip(tag.name));
  }
  return wrapper;
}

function badge(text, className) {
  const element = document.createElement("span");
  element.className = `badge ${className || ""}`.trim();
  element.textContent = text;
  return element;
}

function iconButton(label, icon, onClick, className = "") {
  const button = document.createElement("button");
  button.type = "button";
  button.className = `icon-button ${className}`.trim();
  button.setAttribute("aria-label", label);
  button.title = label;
  button.innerHTML = icon;
  button.addEventListener("click", onClick);
  return button;
}

function rowActions(item) {
  const wrapper = document.createElement("div");
  wrapper.className = "row-actions";
  wrapper.append(
    iconButton(t("actions.edit"), EDIT_ICON, () => openEditDialog(item)),
    iconButton(t("actions.delete"), DELETE_ICON, () => openConfirmDelete(item), "danger"),
  );
  return wrapper;
}

function cellValue(item, key) {
  switch (key) {
    case "name":
      return item.name;
    case "author":
      return item.author || t("common.unset");
    case "format":
      return item.format.name;
    case "completion":
      return t(`completion.${item.completion}`);
    case "editorial":
      return item.editorial || t("common.unset");
    case "release_year":
      return item.release_year ? String(item.release_year) : t("common.unset");
    case "worth_revisiting":
      return item.worth_revisiting === null
        ? t("common.unset")
        : t(item.worth_revisiting ? "common.yes" : "common.no");
    case "got_from":
      return item.got_from || t("common.unset");
    case "isbn":
      return item.isbn || t("common.unset");
    case "created_at":
      return formatDate(item.created_at);
    default:
      return "";
  }
}

function formatDate(iso) {
  if (!iso) return t("common.unset");
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat(getLocale(), { dateStyle: "medium" }).format(date);
}

function renderTable() {
  updateResultCount();
  const visibleColumns = COLUMN_DEFS.filter(
    (column) => column.always || state.columns[column.key],
  );
  const items = state.items;
  const hasItems = items.length > 0;

  elements.tableWrap.hidden = !hasItems;
  elements.cards.hidden = !hasItems;
  elements.emptyState.hidden = hasItems;
  elements.emptyState.textContent = hasFilters() ? t("list.empty_filtered") : t("list.empty");

  if (!hasItems) {
    elements.itemsHead.replaceChildren();
    elements.itemsBody.replaceChildren();
    elements.cards.replaceChildren();
    return;
  }

  elements.itemsHead.replaceChildren();
  for (const column of visibleColumns) {
    const th = document.createElement("th");
    th.textContent = t(column.labelKey);
    elements.itemsHead.append(th);
  }
  const actionsHead = document.createElement("th");
  actionsHead.textContent = t("fields.actions");
  actionsHead.className = "actions-head";
  elements.itemsHead.append(actionsHead);

  elements.itemsBody.replaceChildren();
  elements.cards.replaceChildren();

  for (const item of items) {
    const tr = document.createElement("tr");
    for (const column of visibleColumns) {
      const td = document.createElement("td");
      if (column.key === "name") td.className = "cell-name";
      if (column.key === "tags") td.className = "cell-tags";
      if (column.key === "completion") {
        td.append(badge(t(`completion.${item.completion}`), `completion-${item.completion}`));
      } else if (column.key === "format") {
        td.append(badge(item.format.name, "format-badge"));
      } else if (column.key === "tags") {
        td.append(tagsCell(item.tags));
      } else {
        td.textContent = cellValue(item, column.key);
      }
      tr.append(td);
    }
    const actions = document.createElement("td");
    actions.className = "cell-actions";
    actions.append(rowActions(item));
    tr.append(actions);
    elements.itemsBody.append(tr);

    elements.cards.append(renderCard(item, visibleColumns));
  }
}

function renderCard(item, visibleColumns) {
  const card = document.createElement("article");
  card.className = "card";

  const header = document.createElement("div");
  header.className = "card-header";
  const title = document.createElement("h3");
  title.textContent = item.name;
  header.append(title, rowActions(item));
  card.append(header);

  const author = document.createElement("p");
  author.className = "card-author";
  author.textContent = item.author || t("common.unset");
  card.append(author);

  const badges = document.createElement("div");
  badges.className = "card-badges";
  badges.append(
    badge(item.format.name, "format-badge"),
    badge(t(`completion.${item.completion}`), `completion-${item.completion}`),
  );
  card.append(badges);

  const details = document.createElement("dl");
  details.className = "card-details";
  for (const column of visibleColumns) {
    if (["name", "author", "format", "completion", "tags"].includes(column.key)) continue;
    const dt = document.createElement("dt");
    dt.textContent = t(column.labelKey);
    const dd = document.createElement("dd");
    dd.textContent = cellValue(item, column.key);
    details.append(dt, dd);
  }
  if (details.childElementCount) {
    card.append(details);
  }

  if (state.columns.tags) {
    const tags = document.createElement("div");
    tags.className = "card-tags";
    const label = document.createElement("span");
    label.className = "card-label";
    label.textContent = t("fields.tags");
    tags.append(label, tagsCell(item.tags));
    card.append(tags);
  }

  return card;
}

function renderColumnToggles() {
  elements.columnToggles.replaceChildren();
  for (const column of OPTIONAL_COLUMNS) {
    const label = document.createElement("label");
    label.className = "column-toggle";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = Boolean(state.columns[column.key]);
    checkbox.addEventListener("change", () => {
      state.columns[column.key] = checkbox.checked;
      saveColumns();
      renderTable();
    });
    const text = document.createElement("span");
    text.textContent = t(column.labelKey);
    label.append(checkbox, text);
    elements.columnToggles.append(label);
  }
}

function renderTagFilter() {
  const query = normalize(state.tagFilterQuery);
  elements.tagFilterOptions.replaceChildren();
  const matching = state.tags.filter((tag) => !query || normalize(tag.name).includes(query));

  if (!matching.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = t("tags.no_matches");
    elements.tagFilterOptions.append(empty);
  } else {
    for (const tag of matching) {
      const label = document.createElement("label");
      label.className = "tag-filter-option";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.value = String(tag.id);
      checkbox.checked = state.filters.tagIds.includes(tag.id);
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) {
          if (!state.filters.tagIds.includes(tag.id)) {
            state.filters.tagIds = [...state.filters.tagIds, tag.id];
          }
        } else {
          state.filters.tagIds = state.filters.tagIds.filter((id) => id !== tag.id);
        }
        updateTagFilterSummary();
        refreshItems();
      });
      const text = document.createElement("span");
      text.textContent = tag.name;
      label.append(checkbox, text);
      elements.tagFilterOptions.append(label);
    }
  }
  updateTagFilterSummary();
}

function updateTagFilterSummary() {
  const count = state.filters.tagIds.length;
  if (count === 0) {
    elements.tagFilterSummary.classList.add("hidden");
    elements.tagFilterSummary.textContent = "";
  } else {
    elements.tagFilterSummary.classList.remove("hidden");
    elements.tagFilterSummary.textContent = t("filters.tags_selected", { count });
  }
}

function clearFormErrors() {
  elements.formError.classList.add("hidden");
  elements.formError.textContent = "";
  elements.tagError.textContent = "";
  elements.tagInput.classList.remove("is-invalid");
  for (const element of elements.itemForm.querySelectorAll(".field-error")) {
    element.textContent = "";
  }
  for (const element of elements.itemForm.querySelectorAll(".is-invalid")) {
    element.classList.remove("is-invalid");
  }
}

function fieldElement(name) {
  if (name === "tags") return elements.tagInput;
  return document.getElementById(`field-${name.replaceAll("_", "-")}`);
}

function showFormError(message, fields = {}) {
  elements.formError.textContent = message;
  elements.formError.classList.remove("hidden");
  for (const [name, code] of Object.entries(fields)) {
    const target = fieldElement(name);
    const errorElement = elements.itemForm.querySelector(`[data-error-for="${name}"]`);
    const params = {};
    if (code === "out_of_range") {
      params.min = state.config.release_year_min;
      params.max = state.config.release_year_max;
    }
    if (code === "tag_too_long") params.max = tagMax();
    const text = errorText(code, params);
    if (name === "tags") {
      elements.tagError.textContent = text;
    } else if (errorElement) {
      errorElement.textContent = text;
    }
    if (target) {
      target.classList.add("is-invalid");
    }
  }
  elements.formError.scrollIntoView({ block: "nearest" });
}

function clearTagError() {
  elements.tagError.textContent = "";
  elements.tagInput.classList.remove("is-invalid");
}

function updateTagCounter() {
  elements.tagCounter.textContent = t("tags.counter", {
    count: elements.tagInput.value.length,
    max: tagMax(),
  });
}

function renderSelectedTags() {
  elements.selectedTags.replaceChildren();
  for (const name of state.formTags) {
    elements.selectedTags.append(makeTagChip(name, { removable: true }));
  }
}

function findExistingTag(name) {
  const key = normalize(name);
  return state.tags.find((tag) => normalize(tag.name) === key) || null;
}

function addTag(raw) {
  const value = raw.trim();
  if (!value) {
    elements.tagError.textContent = t("tags.empty");
    elements.tagInput.classList.add("is-invalid");
    return false;
  }
  if (value.length > tagMax()) {
    elements.tagError.textContent = t("tags.too_long", { max: tagMax() });
    elements.tagInput.classList.add("is-invalid");
    return false;
  }
  if (state.formTags.some((tag) => normalize(tag) === normalize(value))) {
    elements.tagError.textContent = t("tags.duplicate");
    elements.tagInput.classList.add("is-invalid");
    return false;
  }
  if (state.formTags.length >= state.config.max_tags_per_item) {
    elements.tagError.textContent = t("errors.too_many_tags", {
      max: state.config.max_tags_per_item,
    });
    elements.tagInput.classList.add("is-invalid");
    return false;
  }
  const existing = findExistingTag(value);
  state.formTags.push(existing ? existing.name : value);
  renderSelectedTags();
  elements.tagInput.value = "";
  updateTagCounter();
  clearTagError();
  hideTagSuggestions();
  elements.tagInput.focus();
  return true;
}

function removeTag(name) {
  const key = normalize(name);
  state.formTags = state.formTags.filter((tag) => normalize(tag) !== key);
  renderSelectedTags();
  clearTagError();
  elements.tagInput.focus();
}

function hideTagSuggestions() {
  elements.tagSuggestions.classList.add("hidden");
  elements.tagSuggestions.replaceChildren();
  elements.tagInput.setAttribute("aria-expanded", "false");
  state.tagOptions = [];
  state.activeSuggestion = -1;
}

function renderTagSuggestions() {
  elements.tagSuggestions.replaceChildren();
  if (!state.tagOptions.length) {
    hideTagSuggestions();
    return;
  }
  state.activeSuggestion = Math.min(
    Math.max(state.activeSuggestion, -1),
    state.tagOptions.length - 1,
  );
  state.tagOptions.forEach((option, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `suggestion${index === state.activeSuggestion ? " active" : ""}${
      option.create ? " create" : ""
    }`;
    button.setAttribute("role", "option");
    button.setAttribute("aria-selected", index === state.activeSuggestion ? "true" : "false");
    button.textContent = option.create
      ? t("tags.create", { name: option.name })
      : option.name;
    button.addEventListener("mousedown", (event) => event.preventDefault());
    button.addEventListener("click", () => chooseTagOption(index));
    elements.tagSuggestions.append(button);
  });
  elements.tagSuggestions.classList.remove("hidden");
  elements.tagInput.setAttribute("aria-expanded", "true");
}

async function fetchTagSuggestions(query) {
  const requestId = ++state.tagRequestId;
  try {
    const tags = await api(`/api/tags?q=${encodeURIComponent(query)}&limit=8`);
    if (requestId !== state.tagRequestId) return;
    const options = tags
      .filter((tag) => !state.formTags.some((selected) => normalize(selected) === normalize(tag.name)))
      .map((tag) => ({ name: tag.name, create: false }));
    const trimmed = query.trim();
    const alreadySelected = state.formTags.some(
      (selected) => normalize(selected) === normalize(trimmed),
    );
    const exact = tags.some((tag) => normalize(tag.name) === normalize(trimmed));
    if (trimmed && !exact && !alreadySelected && trimmed.length <= tagMax()) {
      options.push({ name: trimmed, create: true });
    }
    state.tagOptions = options;
    state.activeSuggestion = -1;
    renderTagSuggestions();
  } catch {
    if (requestId === state.tagRequestId) hideTagSuggestions();
  }
}

function scheduleTagSuggestions() {
  clearTimeout(state.tagTimer);
  const query = elements.tagInput.value.trim();
  if (!query) {
    fetchTagSuggestions("");
    return;
  }
  state.tagTimer = setTimeout(() => fetchTagSuggestions(query), 160);
}

function chooseTagOption(index) {
  const option = state.tagOptions[index];
  if (!option) return;
  if (addTag(option.name)) {
    return;
  }
}

function handleTagKeydown(event) {
  if (event.key === "Enter") {
    event.preventDefault();
    if (state.tagOptions.length && state.activeSuggestion >= 0) {
      chooseTagOption(state.activeSuggestion);
    } else {
      addTag(elements.tagInput.value);
    }
    return;
  }
  if (event.key === "ArrowDown") {
    event.preventDefault();
    if (!state.tagOptions.length) {
      fetchTagSuggestions(elements.tagInput.value.trim());
      return;
    }
    state.activeSuggestion =
      state.activeSuggestion < state.tagOptions.length - 1 ? state.activeSuggestion + 1 : 0;
    renderTagSuggestions();
    return;
  }
  if (event.key === "ArrowUp") {
    event.preventDefault();
    if (!state.tagOptions.length) return;
    state.activeSuggestion =
      state.activeSuggestion > 0 ? state.activeSuggestion - 1 : state.tagOptions.length - 1;
    renderTagSuggestions();
    return;
  }
  if (event.key === "Escape") {
    hideTagSuggestions();
  }
}

function updateDialogTitle() {
  elements.itemDialogTitle.textContent = t(
    state.editingId ? "dialog.edit_title" : "dialog.add_title",
  );
}

function openCreateDialog() {
  state.editingId = null;
  state.formTags = [];
  state.pendingForce = false;
  state.duplicateCandidates = [];
  elements.itemForm.reset();
  clearFormErrors();
  populateFormSelects();
  elements.fieldCompletion.value = "no";
  elements.fieldWorth.value = "";
  const remembered = lastFormat();
  const defaultFormat = state.formats.some((format) => format.name === remembered)
    ? remembered
    : state.formats.some((format) => format.name === "libro")
      ? "libro"
      : state.formats[0]?.name || "";
  elements.fieldFormat.value = defaultFormat;
  renderSelectedTags();
  updateTagCounter();
  hideTagSuggestions();
  updateDialogTitle();
  elements.itemDialog.showModal();
  elements.fieldName.focus();
}

function openEditDialog(item) {
  state.editingId = item.id;
  state.formTags = item.tags.map((tag) => tag.name);
  state.pendingForce = false;
  state.duplicateCandidates = [];
  elements.itemForm.reset();
  clearFormErrors();
  populateFormSelects();
  elements.fieldName.value = item.name;
  elements.fieldAuthor.value = item.author || "";
  elements.fieldEditorial.value = item.editorial || "";
  elements.fieldReleaseYear.value = item.release_year ? String(item.release_year) : "";
  elements.fieldFormat.value = item.format.name;
  elements.fieldCompletion.value = item.completion;
  elements.fieldWorth.value =
    item.worth_revisiting === null ? "" : item.worth_revisiting ? "yes" : "no";
  elements.fieldGotFrom.value = item.got_from || "";
  elements.fieldIsbn.value = item.isbn || "";
  renderSelectedTags();
  updateTagCounter();
  hideTagSuggestions();
  updateDialogTitle();
  elements.itemDialog.showModal();
  elements.fieldName.focus();
}

function collectForm() {
  const yearRaw = elements.fieldReleaseYear.value.trim();
  return {
    name: elements.fieldName.value.trim(),
    author: elements.fieldAuthor.value.trim() || null,
    editorial: elements.fieldEditorial.value.trim() || null,
    release_year: yearRaw ? Number(yearRaw) : null,
    format: elements.fieldFormat.value.trim(),
    completion: elements.fieldCompletion.value,
    worth_revisiting:
      elements.fieldWorth.value === ""
        ? null
        : elements.fieldWorth.value === "yes",
    tags: [...state.formTags],
    got_from: elements.fieldGotFrom.value.trim() || null,
    isbn: elements.fieldIsbn.value.trim() || null,
  };
}

function validateForm(payload) {
  const fields = {};
  if (!payload.name) fields.name = "required";
  if (!payload.format) fields.format = "required";
  if (!COMPLETIONS.includes(payload.completion)) fields.completion = "invalid_option";
  if (
    payload.release_year !== null &&
    (!Number.isInteger(payload.release_year) ||
      payload.release_year < state.config.release_year_min ||
      payload.release_year > state.config.release_year_max)
  ) {
    fields.release_year = "out_of_range";
  }
  return fields;
}

async function saveItem(force = false) {
  const uncommitted = elements.tagInput.value.trim();
  if (uncommitted && !addTag(uncommitted)) {
    return;
  }

  clearFormErrors();
  const payload = collectForm();
  const fields = validateForm(payload);
  if (Object.keys(fields).length) {
    showFormError(t("errors.validation_error"), fields);
    return;
  }

  const editingId = state.editingId;
  elements.saveButton.disabled = true;
  elements.saveButton.textContent = t("actions.saving");
  try {
    if (editingId === null) {
      await api("/api/items", { method: "POST", body: { ...payload, force } });
    } else {
      await api(`/api/items/${editingId}`, { method: "PUT", body: { ...payload, force } });
    }
    state.pendingForce = false;
    rememberLastFormat(payload.format);
    elements.itemDialog.close();
    showToast(t("toast.saved"));
    await refreshLookups().catch(() => {});
    await refreshItems();
  } catch (error) {
    if (error instanceof ApiError && error.status === 409 && error.error.code === "possible_duplicate") {
      state.pendingForce = true;
      state.duplicateCandidates = error.error.candidates || [];
      renderDuplicateCandidates();
      elements.duplicateDialog.showModal();
    } else if (error instanceof ApiError) {
      const params = { ...(error.error.params || {}) };
      if (error.error.code === "out_of_range") {
        params.min = state.config.release_year_min;
        params.max = state.config.release_year_max;
      }
      if (error.error.code === "tag_too_long") params.max = tagMax();
      const serverFields = { ...(error.error.fields || {}) };
      if (error.error.code === "tag_too_long") serverFields.tags = "tag_too_long";
      if (error.error.code === "invalid_isbn") serverFields.isbn = "invalid_isbn";
      showFormError(
        errorText(error.error.code, params),
        Object.keys(serverFields).length ? serverFields : {},
      );
    } else {
      showFormError(t("errors.generic"));
    }
  } finally {
    elements.saveButton.disabled = false;
    elements.saveButton.textContent = t("actions.save");
  }
}

function renderDuplicateCandidates() {
  elements.duplicateList.replaceChildren();
  if (!state.duplicateCandidates.length) return;
  for (const candidate of state.duplicateCandidates) {
    const row = document.createElement("div");
    row.className = "duplicate-row";
    const title = document.createElement("strong");
    title.textContent = candidate.name;
    const meta = document.createElement("span");
    const bits = [
      candidate.author || t("common.unset"),
      candidate.format,
      t(`completion.${candidate.completion}`),
    ];
    if (candidate.release_year) bits.push(String(candidate.release_year));
    if (candidate.isbn) bits.push(`ISBN ${candidate.isbn}`);
    meta.textContent = bits.join(" · ");
    row.append(title, meta);
    elements.duplicateList.append(row);
  }
}

function openConfirmDelete(item) {
  state.confirmItem = item;
  elements.confirmMessage.textContent = t("delete.message", { name: item.name });
  elements.confirmDialog.showModal();
}

async function deleteConfirmed() {
  const item = state.confirmItem;
  if (!item) return;
  state.confirmItem = null;
  elements.confirmDialog.close();
  try {
    await api(`/api/items/${item.id}`, { method: "DELETE" });
    showToast(t("toast.deleted"));
    await refreshLookups().catch(() => {});
    await refreshItems();
  } catch (error) {
    showBanner(
      error instanceof ApiError && error.error.code === "network"
        ? t("errors.network")
        : t("errors.delete_failed"),
    );
  }
}

function resetFilters() {
  state.filters = { q: "", formatId: "", completion: "", tagIds: [] };
  state.tagFilterQuery = "";
  elements.searchInput.value = "";
  elements.tagFilterSearch.value = "";
  elements.formatFilter.value = "";
  elements.completionFilter.value = "";
  renderTagFilter();
  refreshItems();
}

function handleLocaleChange() {
  updateLanguageToggle();
  populateFormatFilter();
  populateCompletionFilter();
  populateFormSelects();
  renderTagFilter();
  renderColumnToggles();
  renderTable();
  updateDialogTitle();
  updateTagCounter();
  if (state.duplicateCandidates.length) renderDuplicateCandidates();
  if (state.confirmItem) {
    elements.confirmMessage.textContent = t("delete.message", { name: state.confirmItem.name });
  }
}

function bindEvents() {
  elements.addButton.addEventListener("click", openCreateDialog);
  elements.languageToggle.addEventListener("click", toggleLanguage);

  elements.searchInput.addEventListener("input", () => {
    clearTimeout(state.searchTimer);
    state.searchTimer = setTimeout(() => {
      state.filters.q = elements.searchInput.value.trim();
      refreshItems();
    }, 240);
  });
  elements.searchInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      clearTimeout(state.searchTimer);
      state.filters.q = elements.searchInput.value.trim();
      refreshItems();
    }
  });

  elements.formatFilter.addEventListener("change", () => {
    state.filters.formatId = elements.formatFilter.value;
    refreshItems();
  });
  elements.completionFilter.addEventListener("change", () => {
    state.filters.completion = elements.completionFilter.value;
    refreshItems();
  });
  elements.clearFilters.addEventListener("click", resetFilters);
  elements.tagFilterSearch.addEventListener("input", () => {
    state.tagFilterQuery = elements.tagFilterSearch.value;
    renderTagFilter();
  });

  elements.itemForm.addEventListener("submit", (event) => {
    event.preventDefault();
    saveItem(state.pendingForce);
  });
  document.querySelectorAll("[data-close-dialog]").forEach((button) => {
    button.addEventListener("click", () => {
      state.pendingForce = false;
      elements.itemDialog.close();
    });
  });
  document.querySelectorAll("[data-close-duplicate]").forEach((button) => {
    button.addEventListener("click", () => {
      state.pendingForce = false;
      elements.duplicateDialog.close();
    });
  });
  elements.duplicateDialog.addEventListener("close", () => {
    // Closing with Escape must not leave a pending override behind.
    state.pendingForce = false;
  });
  elements.saveAnywayButton.addEventListener("click", () => {
    elements.duplicateDialog.close();
    saveItem(true);
  });
  document.querySelectorAll("[data-close-confirm]").forEach((button) => {
    button.addEventListener("click", () => {
      state.confirmItem = null;
      elements.confirmDialog.close();
    });
  });
  elements.confirmDeleteButton.addEventListener("click", deleteConfirmed);

  elements.tagInput.addEventListener("input", () => {
    updateTagCounter();
    clearTagError();
    scheduleTagSuggestions();
  });
  elements.tagInput.addEventListener("focus", () => {
    if (!elements.tagInput.value.trim()) fetchTagSuggestions("");
  });
  elements.tagInput.addEventListener("keydown", handleTagKeydown);
  elements.tagAdd.addEventListener("click", () => addTag(elements.tagInput.value));

  document.addEventListener("click", (event) => {
    if (!event.target.closest(".tag-field")) {
      hideTagSuggestions();
    }
  });

  onLocaleChange(handleLocaleChange);
}

async function init() {
  bindEvents();
  try {
    await loadLocale(savedLocale(), { persist: false });
  } catch {
    /* Keep the Spanish fallback text already present in the HTML. */
  }
  try {
    state.config = await api("/api/config");
    applyConfigToUi();
  } catch {
    showBanner(t("errors.config_failed"));
  }
  try {
    await refreshLookups();
  } catch {
    showBanner(t("errors.load_failed"));
  }
  await refreshItems();
  renderColumnToggles();
  updateLanguageToggle();
}

init();
