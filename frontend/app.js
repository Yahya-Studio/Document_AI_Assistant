"use strict";

/**
 * Document Assistant — Frontend Web Controller
 * Instant-loading SPA controller with bilingual RTL/LTR layout,
 * per-block bidirectional Markdown rendering, Light/Dark persistence,
 * tab navigation, document upload/reprocess/delete, and quality evaluation.
 */

const state = {
  language: "ar",
  theme: "light",
  strings: {},
  health: null,
  documents: [],
  stagedFiles: [],
  messages: [],
  isAsking: false,
  activeTab: "chat",
};

const els = {};

function cacheElements() {
  const ids = [
    "app-sidebar",
    "sidebar-backdrop",
    "workspace-shell",
    "open-sidebar-btn",
    "close-sidebar-btn",
    "new-chat-btn",
    "stat-docs",
    "stat-chunks",
    "setting-chunk-size",
    "setting-chunk-overlap",
    "setting-top-k",
    "setting-top-k-val",
    "setting-search-mode",
    "setting-rerank",
    "lang-ar-btn",
    "lang-en-btn",
    "theme-light-btn",
    "theme-dark-btn",
    "header-lang-toggle",
    "header-theme-toggle",
    "api-missing-alert",
    "chat-messages",
    "chat-form",
    "chat-doc-filter",
    "chat-input",
    "chat-send-btn",
    "dropzone",
    "file-input",
    "upload-help-text",
    "upload-queue-wrap",
    "upload-queue-title",
    "upload-queue-list",
    "clear-queue-btn",
    "force-reprocess-chk",
    "process-upload-btn",
    "upload-progress-bar",
    "upload-results-log",
    "documents-list",
    "eval-form",
    "eval-question",
    "eval-ground-truth",
    "eval-run-btn",
    "eval-results-card",
    "eval-score-precision",
    "eval-score-recall",
    "eval-score-faithfulness",
    "eval-answer-body",
    "toast-region",
  ];
  for (const id of ids) {
    els[id] = document.getElementById(id);
  }
  els.tabButtons = Array.from(document.querySelectorAll(".tab-btn"));
  els.tabPanels = {
    chat: document.getElementById("panel-chat"),
    documents: document.getElementById("panel-documents"),
    evaluation: document.getElementById("panel-evaluation"),
  };
}

function t(key, vars = {}) {
  const parts = key.split(".");
  let node = state.strings;
  for (const part of parts) {
    if (node && typeof node === "object" && part in node) {
      node = node[part];
    } else {
      return key;
    }
  }
  let text = String(node);
  for (const [k, v] of Object.entries(vars)) {
    text = text.replaceAll(`{${k}}`, String(v));
  }
  return text;
}

function translateError(errorCode, fallback) {
  const errors = state.strings?.errors;
  if (errors && errorCode && errorCode in errors) {
    return errors[errorCode];
  }
  return fallback || t("errors.internal_error");
}

function detectBlockDir(text) {
  const arabicMatches = String(text || "").match(/[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]/g);
  const latinMatches = String(text || "").match(/[A-Za-z]/g);
  const arCount = arabicMatches ? arabicMatches.length : 0;
  const enCount = latinMatches ? latinMatches.length : 0;
  if (arCount === 0 && enCount === 0) return state.language === "ar" ? "rtl" : "ltr";
  if (arCount === 0) return "ltr";
  if (arCount >= 3 || arCount >= enCount) return "rtl";
  return "ltr";
}

function showToast(message, variant = "info") {
  const colors = {
    info: "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900 border-slate-700 dark:border-slate-300",
    success: "bg-emerald-600 text-white border-emerald-500",
    warning: "bg-amber-500 text-slate-950 border-amber-400",
    error: "bg-red-600 text-white border-red-500",
  };
  const toast = document.createElement("div");
  toast.className = `pointer-events-auto rounded-xl border px-4 py-2.5 text-sm font-medium shadow-lg animate-enter ${colors[variant] || colors.info}`;
  toast.textContent = message;
  els["toast-region"].appendChild(toast);
  window.setTimeout(() => toast.remove(), 4200);
}

function applyTheme(theme) {
  state.theme = theme === "dark" ? "dark" : "light";
  const html = document.documentElement;
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.content = state.theme;
  }
  html.classList.toggle("dark", state.theme === "dark");
  try {
    localStorage.setItem("color-scheme", state.theme);
  } catch (_) {}

  const activeBtn = "bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-xs";
  const inactiveBtn = "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100";

  els["theme-light-btn"].className = `flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${state.theme === "light" ? activeBtn : inactiveBtn}`;
  els["theme-dark-btn"].className = `flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${state.theme === "dark" ? activeBtn : inactiveBtn}`;

  const sunIcon = document.getElementById("header-sun-icon");
  const moonIcon = document.getElementById("header-moon-icon");
  if (sunIcon && moonIcon) {
    sunIcon.classList.toggle("hidden", state.theme !== "dark");
    moonIcon.classList.toggle("hidden", state.theme === "dark");
  }
}

function applyLanguageUI(language) {
  state.language = language === "en" ? "en" : "ar";
  const dir = state.language === "ar" ? "rtl" : "ltr";
  document.documentElement.lang = state.language;
  document.documentElement.dir = dir;
  try {
    localStorage.setItem("app-language", state.language);
  } catch (_) {}

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) el.textContent = t(key);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (key) el.setAttribute("placeholder", t(key));
  });

  if (state.health) {
    els["upload-help-text"].textContent = t("upload_help", {
      max_mb: state.health.max_file_size_mb,
    });
  }

  const activeBtn = "bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-300 shadow-xs";
  const inactiveBtn = "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100";
  els["lang-ar-btn"].className = `px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${state.language === "ar" ? activeBtn : inactiveBtn}`;
  els["lang-en-btn"].className = `px-3 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${state.language === "en" ? activeBtn : inactiveBtn}`;
  els["header-lang-toggle"].textContent = state.language === "ar" ? "EN" : "ع";

  renderHealthStatus();
  renderChatMessages();
  renderDocumentsList();
  renderDocumentFilterOptions();
  renderStagedQueue();
}

async function fetchLocale(language) {
  const res = await fetch(`/api/locales/${language}`);
  if (!res.ok) throw new Error("Failed to load locale");
  const data = await res.json();
  state.strings = data.strings || {};
}

async function persistPreferences(language, theme) {
  try {
    await fetch("/api/preferences", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language, theme }),
    });
  } catch (_) {}
}

async function switchLanguage(language) {
  if (language === state.language && Object.keys(state.strings).length > 0) return;
  await fetchLocale(language);
  applyLanguageUI(language);
  await persistPreferences(state.language, state.theme);
}

async function switchTheme(theme) {
  applyTheme(theme);
  await persistPreferences(state.language, state.theme);
}

async function refreshHealth() {
  const res = await fetch("/api/health");
  if (!res.ok) return;
  state.health = await res.json();
  renderHealthStatus();
}

function renderHealthStatus() {
  if (!state.health) return;
  els["stat-docs"].textContent = String(state.health.indexed_documents);
  els["stat-chunks"].textContent = String(state.health.total_chunks);
  els["upload-help-text"].textContent = t("upload_help", {
    max_mb: state.health.max_file_size_mb,
  });

  const configured = Boolean(state.health.api_key_configured);
  els["api-missing-alert"].classList.toggle("hidden", configured);
  els["chat-send-btn"].disabled = !configured || state.isAsking;
}

function switchTab(tabName) {
  state.activeTab = tabName;
  for (const btn of els.tabButtons) {
    const isActive = btn.dataset.tab === tabName;
    btn.setAttribute("aria-selected", String(isActive));
    btn.tabIndex = isActive ? 0 : -1;
    btn.className = isActive
      ? "tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400 whitespace-nowrap cursor-pointer transition-colors"
      : "tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-semibold border-b-2 border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200 whitespace-nowrap cursor-pointer transition-colors";
  }
  for (const [key, panel] of Object.entries(els.tabPanels)) {
    const isHidden = key !== tabName;
    panel.hidden = isHidden;
    panel.classList.toggle("hidden", isHidden);
  }
}

/* ---------- Safe DOM Markdown Renderer with per-block LTR/RTL ---------- */

function appendInlineNodes(parent, text) {
  const tokenRegex = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let lastIdx = 0;
  let match;
  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      parent.appendChild(document.createTextNode(text.slice(lastIdx, match.index)));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      const strong = document.createElement("strong");
      strong.textContent = token.slice(2, -2);
      parent.appendChild(strong);
    } else if (token.startsWith("`") && token.endsWith("`")) {
      const code = document.createElement("code");
      code.className = "inline-code";
      code.textContent = token.slice(1, -1);
      parent.appendChild(code);
    }
    lastIdx = match.index + token.length;
  }
  if (lastIdx < text.length) {
    parent.appendChild(document.createTextNode(text.slice(lastIdx)));
  }
}

function renderSafeMarkdown(container, markdownText) {
  container.replaceChildren();
  const lines = String(markdownText || "").replace(/\r\n/g, "\n").split("\n");
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (line.trim() === "---" || line.trim() === "***") {
      i++;
      continue;
    }

    if (line.trim().startsWith("```")) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      i++;
      const pre = document.createElement("pre");
      pre.setAttribute("tabindex", "0");
      pre.setAttribute("dir", "ltr");
      const code = document.createElement("code");
      code.textContent = codeLines.join("\n");
      pre.appendChild(code);
      container.appendChild(pre);
      continue;
    }

    if (
      line.includes("|") &&
      i + 1 < lines.length &&
      /^\s*\|?[\s:-]+\|[\s|:-]*$/.test(lines[i + 1])
    ) {
      const parseCells = (row) =>
        row.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());

      const table = document.createElement("table");
      table.setAttribute("dir", detectBlockDir(line));
      const thead = document.createElement("thead");
      const headerRow = document.createElement("tr");
      for (const h of parseCells(line)) {
        const th = document.createElement("th");
        th.scope = "col";
        appendInlineNodes(th, h);
        headerRow.appendChild(th);
      }
      thead.appendChild(headerRow);
      table.appendChild(thead);

      const tbody = document.createElement("tbody");
      i += 2;
      while (i < lines.length && lines[i].includes("|") && lines[i].trim() !== "") {
        const tr = document.createElement("tr");
        for (const cell of parseCells(lines[i])) {
          const td = document.createElement("td");
          appendInlineNodes(td, cell);
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
        i++;
      }
      table.appendChild(tbody);
      container.appendChild(table);
      continue;
    }

    const headingMatch = line.match(/^(#{1,3})\s+(.+)$/);
    if (headingMatch) {
      const level = Math.min(4, headingMatch[1].length + 1);
      const hEl = document.createElement(`h${level}`);
      hEl.setAttribute("dir", detectBlockDir(headingMatch[2]));
      appendInlineNodes(hEl, headingMatch[2]);
      container.appendChild(hEl);
      i++;
      continue;
    }

    if (/^\s*[-*•]\s+/.test(line)) {
      const ul = document.createElement("ul");
      ul.className = "list-disc";
      const itemsText = [];
      while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*[-*•]\s+/, "");
        itemsText.push(itemText);
        const li = document.createElement("li");
        li.setAttribute("dir", detectBlockDir(itemText));
        appendInlineNodes(li, itemText);
        ul.appendChild(li);
        i++;
      }
      ul.setAttribute("dir", detectBlockDir(itemsText.join(" ")));
      container.appendChild(ul);
      continue;
    }

    if (/^\s*\d+[.)]\s+/.test(line)) {
      const ol = document.createElement("ol");
      ol.className = "list-decimal";
      const itemsText = [];
      while (i < lines.length && /^\s*\d+[.)]\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*\d+[.)]\s+/, "");
        itemsText.push(itemText);
        const li = document.createElement("li");
        li.setAttribute("dir", detectBlockDir(itemText));
        appendInlineNodes(li, itemText);
        ol.appendChild(li);
        i++;
      }
      ol.setAttribute("dir", detectBlockDir(itemsText.join(" ")));
      container.appendChild(ol);
      continue;
    }

    if (line.trim() === "") {
      i++;
      continue;
    }

    const pLines = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      lines[i].trim() !== "---" &&
      !lines[i].trim().startsWith("```") &&
      !/^(#{1,3})\s+/.test(lines[i]) &&
      !/^\s*[-*•]\s+/.test(lines[i]) &&
      !/^\s*\d+[.)]\s+/.test(lines[i])
    ) {
      pLines.push(lines[i]);
      i++;
    }
    const textBlock = pLines.join(" ");
    const p = document.createElement("p");
    p.setAttribute("dir", detectBlockDir(textBlock));
    appendInlineNodes(p, textBlock);
    container.appendChild(p);
  }
}

/* ---------- Chat View ---------- */

function createSvgIcon(pathD, classes = "w-4 h-4") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", classes);
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("viewBox", "0 0 24 24");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("stroke-linecap", "round");
  path.setAttribute("stroke-linejoin", "round");
  path.setAttribute("d", pathD);
  svg.appendChild(path);
  return svg;
}

function buildCitationsDisclosure(citations) {
  const details = document.createElement("details");
  details.className = "mt-3 rounded-xl border border-slate-200 dark:border-slate-700/80 bg-slate-50/80 dark:bg-slate-800/50 overflow-hidden";

  const summary = document.createElement("summary");
  summary.className = "flex items-center justify-between gap-2 px-3.5 py-2 text-xs font-bold text-slate-700 dark:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-800 transition-colors";

  const left = document.createElement("span");
  left.className = "flex items-center gap-2";
  left.appendChild(createSvgIcon("M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1", "w-3.5 h-3.5 text-blue-600 dark:text-blue-400"));
  const label = document.createElement("span");
  label.textContent = t("sources_header", { count: citations.length });
  left.appendChild(label);

  const chevron = createSvgIcon("M19 9l-7 7-7-7", "w-4 h-4 text-slate-400 chevron-icon transition-transform duration-200");
  summary.append(left, chevron);
  details.appendChild(summary);

  const body = document.createElement("div");
  body.className = "px-3.5 pb-3 pt-1 flex flex-col gap-2";

  for (const cit of citations) {
    const card = document.createElement("div");
    card.className = "rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-3";

    const metaRow = document.createElement("div");
    metaRow.className = "flex flex-wrap items-center justify-between gap-2 mb-1.5";

    const fileBadge = document.createElement("span");
    fileBadge.className = "text-xs font-bold text-blue-700 dark:text-blue-300";
    const pageStr = cit.page_number != null
      ? t("source_page", { page: cit.page_number })
      : t("source_no_page");
    fileBadge.textContent = `${cit.filename} · ${pageStr}`;

    const scoreBadge = document.createElement("span");
    scoreBadge.className = "text-[11px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300";
    scoreBadge.textContent = t("source_score", { score: Number(cit.score || 0).toFixed(2) });

    metaRow.append(fileBadge, scoreBadge);

    const snippet = document.createElement("p");
    snippet.className = "text-xs text-slate-600 dark:text-slate-300 leading-relaxed whitespace-pre-wrap";
    snippet.setAttribute("dir", detectBlockDir(cit.snippet));
    snippet.textContent = cit.snippet;

    card.append(metaRow, snippet);
    body.appendChild(card);
  }

  details.appendChild(body);
  return details;
}

function renderChatMessages() {
  const container = els["chat-messages"];
  container.replaceChildren();

  const totalChunks = state.health ? state.health.total_chunks : 0;

  if (state.messages.length === 0) {
    const emptyBox = document.createElement("div");
    emptyBox.className = "my-auto mx-auto max-w-xl w-full rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/80 p-6 sm:p-8 text-center shadow-xs animate-enter";

    const iconWrap = document.createElement("div");
    iconWrap.className = "w-14 h-14 mx-auto mb-4 rounded-2xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 flex items-center justify-center";
    iconWrap.appendChild(createSvgIcon("M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z", "w-7 h-7"));
    emptyBox.appendChild(iconWrap);

    const msg = document.createElement("p");
    msg.className = "text-sm sm:text-base font-medium text-slate-700 dark:text-slate-200 leading-relaxed";
    msg.textContent = totalChunks === 0 ? t("chat_empty_no_docs") : t("chat_empty_ready");
    emptyBox.appendChild(msg);

    if (totalChunks === 0) {
      const goBtn = document.createElement("button");
      goBtn.type = "button";
      goBtn.className = "mt-4 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold transition-colors cursor-pointer";
      goBtn.textContent = t("chat_empty_go_docs");
      goBtn.addEventListener("click", () => switchTab("documents"));
      emptyBox.appendChild(goBtn);
    } else {
      const chipsWrap = document.createElement("div");
      chipsWrap.className = "mt-5 flex flex-wrap justify-center gap-2";
      for (const key of ["chat_sample_1", "chat_sample_2", "chat_sample_3"]) {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 hover:border-blue-500 dark:hover:border-blue-400 text-xs font-medium text-slate-700 dark:text-slate-200 transition-colors cursor-pointer text-start";
        chip.textContent = t(key);
        chip.addEventListener("click", () => {
          els["chat-input"].value = t(key);
          els["chat-input"].focus();
        });
        chipsWrap.appendChild(chip);
      }
      emptyBox.appendChild(chipsWrap);
    }

    container.appendChild(emptyBox);
    return;
  }

  for (const msg of state.messages) {
    const row = document.createElement("div");
    row.className = `flex gap-3 animate-enter ${msg.role === "user" ? "justify-end" : "justify-start"}`;

    const bubble = document.createElement("div");
    if (msg.role === "user") {
      bubble.className = "max-w-[85%] sm:max-w-[75%] rounded-2xl rounded-se-sm bg-blue-600 text-white px-4 py-3 shadow-xs";
      const p = document.createElement("p");
      p.className = "text-sm leading-relaxed whitespace-pre-wrap";
      p.setAttribute("dir", detectBlockDir(msg.content));
      p.textContent = msg.content;
      bubble.appendChild(p);
    } else {
      bubble.className = "max-w-[95%] sm:max-w-[88%] w-full rounded-2xl rounded-ss-sm bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 px-4 py-3.5 shadow-xs";

      const topBar = document.createElement("div");
      topBar.className = "flex items-center justify-between gap-2 mb-2";

      const iconBox = document.createElement("span");
      iconBox.className = "w-6 h-6 rounded-lg bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center";
      iconBox.appendChild(createSvgIcon("M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z", "w-3.5 h-3.5"));

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer";
      copyBtn.appendChild(createSvgIcon("M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z", "w-3.5 h-3.5"));
      const copyLabel = document.createElement("span");
      copyLabel.textContent = t("btn_copy");
      copyBtn.appendChild(copyLabel);
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(msg.content);
          copyLabel.textContent = t("btn_copied");
          window.setTimeout(() => { copyLabel.textContent = t("btn_copy"); }, 1600);
        } catch (_) {}
      });

      topBar.append(iconBox, copyBtn);
      bubble.appendChild(topBar);

      const contentDiv = document.createElement("div");
      contentDiv.className = "prose-msg text-slate-800 dark:text-slate-100";
      renderSafeMarkdown(contentDiv, msg.content);
      bubble.appendChild(contentDiv);

      if (msg.hasSufficientContext === false && totalChunks > 0) {
        const note = document.createElement("div");
        note.className = "mt-2 text-xs font-medium text-amber-700 dark:text-amber-300";
        note.textContent = t("insufficient_context_badge");
        bubble.appendChild(note);
      }

      if (Array.isArray(msg.citations) && msg.citations.length > 0) {
        bubble.appendChild(buildCitationsDisclosure(msg.citations));
      }
    }

    row.appendChild(bubble);
    container.appendChild(row);
  }

  if (state.isAsking) {
    const typingRow = document.createElement("div");
    typingRow.className = "flex justify-start animate-enter";
    const typingBubble = document.createElement("div");
    typingBubble.className = "rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 px-4 py-3 flex items-center gap-3";
    const dots = document.createElement("div");
    dots.className = "flex items-center gap-1.5";
    for (let i = 0; i < 3; i++) {
      const dot = document.createElement("span");
      dot.className = "w-2 h-2 rounded-full bg-blue-600 dark:bg-blue-400 typing-dot";
      dots.appendChild(dot);
    }
    const label = document.createElement("span");
    label.className = "text-xs text-slate-500 dark:text-slate-400";
    label.textContent = t("chat_thinking");
    typingBubble.append(dots, label);
    typingRow.appendChild(typingBubble);
    container.appendChild(typingRow);
  }

  container.scrollTop = container.scrollHeight;
}

async function handleChatSubmit(event) {
  event.preventDefault();
  const question = els["chat-input"].value.trim();
  if (!question || state.isAsking) return;

  els["chat-input"].value = "";
  state.messages.push({ role: "user", content: question });
  state.isAsking = true;
  renderHealthStatus();
  renderChatMessages();

  const selectedDocId = els["chat-doc-filter"].value;
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        top_k: Number(els["setting-top-k"].value) || 4,
        search_mode: els["setting-search-mode"].value || "semantic",
        enable_reranking: els["setting-rerank"].checked,
        doc_ids: selectedDocId ? [selectedDocId] : null,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      const errText = translateError(data.error_code, data.detail);
      state.messages.push({
        role: "assistant",
        content: errText,
        citations: [],
        hasSufficientContext: false,
      });
      showToast(errText, "error");
    } else {
      state.messages.push({
        role: "assistant",
        content: data.answer,
        citations: data.citations || [],
        hasSufficientContext: data.has_sufficient_context,
      });
    }
  } catch (_) {
    const errText = translateError("api_connection_error");
    state.messages.push({
      role: "assistant",
      content: errText,
      citations: [],
      hasSufficientContext: false,
    });
    showToast(errText, "error");
  } finally {
    state.isAsking = false;
    renderHealthStatus();
    renderChatMessages();
  }
}

/* ---------- Document Manager ---------- */

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function stageFiles(fileList) {
  const existingKeys = new Set(state.stagedFiles.map((f) => `${f.name}:${f.size}`));
  for (const file of fileList) {
    const key = `${file.name}:${file.size}`;
    if (!existingKeys.has(key)) {
      state.stagedFiles.push(file);
      existingKeys.add(key);
    }
  }
  renderStagedQueue();
}

function renderStagedQueue() {
  const count = state.stagedFiles.length;
  els["upload-queue-wrap"].classList.toggle("hidden", count === 0);
  els["process-upload-btn"].disabled = count === 0;
  els["upload-queue-title"].textContent = t("selected_files_count", { count });

  const list = els["upload-queue-list"];
  list.replaceChildren();
  state.stagedFiles.forEach((file, idx) => {
    const li = document.createElement("li");
    li.className = "flex items-center justify-between gap-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/60 px-3 py-2 text-xs";

    const info = document.createElement("span");
    info.className = "font-medium text-slate-800 dark:text-slate-200 truncate";
    info.textContent = `${file.name} (${formatBytes(file.size)})`;

    const rmBtn = document.createElement("button");
    rmBtn.type = "button";
    rmBtn.className = "text-slate-400 hover:text-red-500 p-1 cursor-pointer";
    rmBtn.setAttribute("aria-label", `Remove ${file.name}`);
    rmBtn.appendChild(createSvgIcon("M6 18L18 6M6 6l12 12", "w-4 h-4"));
    rmBtn.addEventListener("click", () => {
      state.stagedFiles.splice(idx, 1);
      renderStagedQueue();
    });

    li.append(info, rmBtn);
    list.appendChild(li);
  });
}

async function handleProcessUpload() {
  if (state.stagedFiles.length === 0) return;

  const chunkSize = Number(els["setting-chunk-size"].value) || 1000;
  const chunkOverlap = Number(els["setting-chunk-overlap"].value) || 200;
  if (chunkOverlap >= chunkSize) {
    showToast("Chunk overlap must be smaller than chunk size.", "error");
    return;
  }

  const formData = new FormData();
  for (const file of state.stagedFiles) {
    formData.append("files", file);
  }
  formData.append("chunk_size", String(chunkSize));
  formData.append("chunk_overlap", String(chunkOverlap));
  formData.append("force_reprocess", String(els["force-reprocess-chk"].checked));

  els["process-upload-btn"].disabled = true;
  els["upload-progress-bar"].classList.remove("hidden");
  els["upload-results-log"].replaceChildren();

  try {
    const res = await fetch("/api/documents/upload", {
      method: "POST",
      body: formData,
    });
    const results = await res.json();
    if (!res.ok) {
      showToast(translateError(results.error_code, results.detail), "error");
      return;
    }

    for (const item of results) {
      const alert = document.createElement("div");
      alert.className = "rounded-xl border px-3.5 py-2.5 text-xs font-medium animate-enter";

      if (item.outcome === "success") {
        alert.className += " bg-emerald-50 dark:bg-emerald-950/50 border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200";
        alert.textContent = t("doc_success", {
          filename: item.filename,
          chunks: item.record?.chunk_count ?? 0,
        });
      } else if (item.outcome === "duplicate") {
        alert.className += " bg-blue-50 dark:bg-blue-950/50 border-blue-200 dark:border-blue-800 text-blue-800 dark:text-blue-200";
        alert.textContent = t("doc_duplicate", { filename: item.filename });
      } else if (item.outcome === "needs_ocr") {
        alert.className += " bg-amber-50 dark:bg-amber-950/50 border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200";
        alert.textContent = t("doc_needs_ocr_alert", { filename: item.filename });
      } else {
        alert.className += " bg-red-50 dark:bg-red-950/50 border-red-200 dark:border-red-800 text-red-800 dark:text-red-200";
        alert.textContent = t("doc_failed_alert", {
          filename: item.filename,
          error: translateError(item.error_code, item.message),
        });
      }
      els["upload-results-log"].appendChild(alert);
    }

    state.stagedFiles = [];
    els["file-input"].value = "";
    renderStagedQueue();
    await Promise.all([refreshDocuments(), refreshHealth()]);
    renderChatMessages();
  } catch (_) {
    showToast(translateError("internal_error"), "error");
  } finally {
    els["upload-progress-bar"].classList.add("hidden");
    els["process-upload-btn"].disabled = state.stagedFiles.length === 0;
  }
}

async function refreshDocuments() {
  const res = await fetch("/api/documents");
  if (!res.ok) return;
  state.documents = await res.json();
  renderDocumentsList();
  renderDocumentFilterOptions();
}

function renderDocumentFilterOptions() {
  const select = els["chat-doc-filter"];
  const prev = select.value;
  select.replaceChildren();

  const allOpt = document.createElement("option");
  allOpt.value = "";
  allOpt.textContent = t("chat_filter_all");
  select.appendChild(allOpt);

  for (const doc of state.documents) {
    if (doc.status === "success") {
      const opt = document.createElement("option");
      opt.value = doc.doc_id;
      opt.textContent = doc.filename;
      select.appendChild(opt);
    }
  }
  if (Array.from(select.options).some((o) => o.value === prev)) {
    select.value = prev;
  }
}

function renderDocumentsList() {
  const list = els["documents-list"];
  list.replaceChildren();

  if (state.documents.length === 0) {
    const empty = document.createElement("div");
    empty.className = "rounded-xl border border-dashed border-slate-200 dark:border-slate-700 p-6 text-center text-sm text-slate-500 dark:text-slate-400";
    empty.textContent = t("docs_empty_state");
    list.appendChild(empty);
    return;
  }

  const statusStyles = {
    success: { cls: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800", key: "status_success" },
    needs_ocr: { cls: "bg-amber-50 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border-amber-200 dark:border-amber-800", key: "status_needs_ocr" },
    failed: { cls: "bg-red-50 text-red-700 dark:bg-red-950/60 dark:text-red-300 border-red-200 dark:border-red-800", key: "status_failed" },
    pending: { cls: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border-slate-200 dark:border-slate-700", key: "status_pending" },
    processing: { cls: "bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 border-blue-200 dark:border-blue-800", key: "status_processing" },
  };

  for (const doc of state.documents) {
    const card = document.createElement("article");
    card.className = "rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 animate-enter";

    const info = document.createElement("div");
    info.className = "min-w-0 flex-1";

    const topRow = document.createElement("div");
    topRow.className = "flex flex-wrap items-center gap-2";

    const nameEl = document.createElement("span");
    nameEl.className = "font-bold text-sm text-slate-900 dark:text-white truncate";
    nameEl.textContent = doc.filename;

    const stInfo = statusStyles[doc.status] || statusStyles.failed;
    const badge = document.createElement("span");
    badge.className = `inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${stInfo.cls}`;
    badge.textContent = t(stInfo.key);

    topRow.append(nameEl, badge);

    const meta = document.createElement("div");
    meta.className = "mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400";
    const pagesText = doc.page_count != null ? String(doc.page_count) : "—";
    meta.textContent = `${t("meta_type")}: ${String(doc.file_type).toUpperCase()} · ${t("meta_size")}: ${formatBytes(doc.file_size_bytes)} · ${t("meta_pages")}: ${pagesText} · ${t("meta_chunks")}: ${doc.chunk_count}`;

    info.append(topRow, meta);

    if (doc.status === "needs_ocr" || doc.status === "failed") {
      const errBanner = document.createElement("p");
      errBanner.className = "mt-2 text-xs text-amber-700 dark:text-amber-300";
      errBanner.textContent = translateError(doc.error_code || "processing_error", doc.error_message);
      info.appendChild(errBanner);
    }

    const actions = document.createElement("div");
    actions.className = "flex items-center gap-2 shrink-0";

    const reprocBtn = document.createElement("button");
    reprocBtn.type = "button";
    reprocBtn.className = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:border-blue-500 hover:text-blue-600 dark:hover:text-blue-400 transition-colors cursor-pointer";
    reprocBtn.appendChild(createSvgIcon("M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15", "w-3.5 h-3.5"));
    const reprocTxt = document.createElement("span");
    reprocTxt.textContent = t("btn_reprocess");
    reprocBtn.appendChild(reprocTxt);
    reprocBtn.addEventListener("click", async () => {
      reprocBtn.disabled = true;
      try {
        const res = await fetch(`/api/documents/${encodeURIComponent(doc.doc_id)}/reprocess`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            chunk_size: Number(els["setting-chunk-size"].value) || 1000,
            chunk_overlap: Number(els["setting-chunk-overlap"].value) || 200,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          showToast(translateError(data.error_code, data.detail), "error");
        } else {
          showToast(t("reprocess_success", { filename: data.filename, chunks: data.chunk_count }), "success");
        }
        await Promise.all([refreshDocuments(), refreshHealth()]);
      } finally {
        reprocBtn.disabled = false;
      }
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-red-200 dark:border-red-900/60 bg-white dark:bg-slate-900 text-xs font-semibold text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/50 transition-colors cursor-pointer";
    delBtn.appendChild(createSvgIcon("M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16", "w-3.5 h-3.5"));
    const delTxt = document.createElement("span");
    delTxt.textContent = t("btn_delete");
    delBtn.appendChild(delTxt);
    delBtn.addEventListener("click", async () => {
      delBtn.disabled = true;
      const res = await fetch(`/api/documents/${encodeURIComponent(doc.doc_id)}`, {
        method: "DELETE",
      });
      if (res.ok) {
        showToast(t("delete_success", { filename: doc.filename }), "success");
        await Promise.all([refreshDocuments(), refreshHealth()]);
        renderChatMessages();
      } else {
        delBtn.disabled = false;
      }
    });

    actions.append(reprocBtn, delBtn);
    card.append(info, actions);
    list.appendChild(card);
  }
}

/* ---------- Evaluation View ---------- */

async function handleEvaluateSubmit(event) {
  event.preventDefault();
  const question = els["eval-question"].value.trim();
  if (!question) return;

  els["eval-run-btn"].disabled = true;
  const groundTruth = els["eval-ground-truth"].value.trim() || null;

  try {
    const res = await fetch("/api/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        ground_truth: groundTruth,
        top_k: Number(els["setting-top-k"].value) || 4,
        search_mode: els["setting-search-mode"].value || "semantic",
        enable_reranking: els["setting-rerank"].checked,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(translateError(data.error_code, data.detail), "error");
      return;
    }

    const { metrics, rag_response } = data;
    els["eval-score-precision"].textContent = (metrics.context_precision ?? 0).toFixed(2);
    els["eval-score-recall"].textContent = metrics.context_recall != null
      ? metrics.context_recall.toFixed(2)
      : t("eval_needs_ground_truth");
    els["eval-score-faithfulness"].textContent = (metrics.faithfulness ?? 0).toFixed(2);
    renderSafeMarkdown(els["eval-answer-body"], rag_response.answer);
    els["eval-results-card"].classList.remove("hidden");
  } catch (_) {
    showToast(translateError("internal_error"), "error");
  } finally {
    els["eval-run-btn"].disabled = false;
  }
}

/* ---------- Mobile Drawer & Events ---------- */

function setSidebarDrawer(open) {
  els["app-sidebar"].classList.toggle("is-open", open);
  els["sidebar-backdrop"].classList.toggle("hidden", !open);
  if (window.innerWidth < 1024) {
    els["workspace-shell"].inert = open;
  } else {
    els["workspace-shell"].inert = false;
  }
}

function bindEvents() {
  els["open-sidebar-btn"].addEventListener("click", () => setSidebarDrawer(true));
  els["close-sidebar-btn"].addEventListener("click", () => setSidebarDrawer(false));
  els["sidebar-backdrop"].addEventListener("click", () => setSidebarDrawer(false));

  els["new-chat-btn"].addEventListener("click", () => {
    state.messages = [];
    renderChatMessages();
    showToast(t("new_chat_success"), "info");
    setSidebarDrawer(false);
  });

  els["setting-top-k"].addEventListener("input", () => {
    els["setting-top-k-val"].textContent = els["setting-top-k"].value;
  });

  els["lang-ar-btn"].addEventListener("click", () => switchLanguage("ar"));
  els["lang-en-btn"].addEventListener("click", () => switchLanguage("en"));
  els["header-lang-toggle"].addEventListener("click", () =>
    switchLanguage(state.language === "ar" ? "en" : "ar")
  );

  els["theme-light-btn"].addEventListener("click", () => switchTheme("light"));
  els["theme-dark-btn"].addEventListener("click", () => switchTheme("dark"));
  els["header-theme-toggle"].addEventListener("click", () =>
    switchTheme(state.theme === "dark" ? "light" : "dark")
  );

  els.tabButtons.forEach((btn, idx) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    btn.addEventListener("keydown", (e) => {
      const isRtl = state.language === "ar";
      const nextKey = isRtl ? "ArrowLeft" : "ArrowRight";
      const prevKey = isRtl ? "ArrowRight" : "ArrowLeft";
      if (e.key === nextKey || e.key === prevKey) {
        e.preventDefault();
        const delta = e.key === nextKey ? 1 : -1;
        const target = els.tabButtons[(idx + delta + els.tabButtons.length) % els.tabButtons.length];
        target.focus();
        switchTab(target.dataset.tab);
      }
    });
  });

  els["chat-form"].addEventListener("submit", handleChatSubmit);
  els["chat-input"].addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      els["chat-form"].requestSubmit();
    }
  });

  els["file-input"].addEventListener("change", (e) => {
    if (e.target.files?.length) stageFiles(e.target.files);
  });
  els["dropzone"].addEventListener("dragover", (e) => {
    e.preventDefault();
    els["dropzone"].classList.add("border-blue-500", "bg-blue-50/60", "dark:bg-blue-950/30");
  });
  els["dropzone"].addEventListener("dragleave", () => {
    els["dropzone"].classList.remove("border-blue-500", "bg-blue-50/60", "dark:bg-blue-950/30");
  });
  els["dropzone"].addEventListener("drop", (e) => {
    e.preventDefault();
    els["dropzone"].classList.remove("border-blue-500", "bg-blue-50/60", "dark:bg-blue-950/30");
    if (e.dataTransfer?.files?.length) stageFiles(e.dataTransfer.files);
  });
  els["clear-queue-btn"].addEventListener("click", () => {
    state.stagedFiles = [];
    els["file-input"].value = "";
    renderStagedQueue();
  });
  els["process-upload-btn"].addEventListener("click", handleProcessUpload);

  els["eval-form"].addEventListener("submit", handleEvaluateSubmit);

  window.addEventListener("storage", (e) => {
    if (e.key === "color-scheme" && (e.newValue === "light" || e.newValue === "dark")) {
      applyTheme(e.newValue);
    }
  });
}

async function initApp() {
  cacheElements();
  bindEvents();

  try {
    const prefRes = await fetch("/api/preferences");
    const prefs = prefRes.ok ? await prefRes.json() : { language: "ar", theme: "light" };
    applyTheme(prefs.theme);
    await fetchLocale(prefs.language);
    await Promise.all([refreshHealth(), refreshDocuments()]);

    if (state.health?.defaults) {
      els["setting-chunk-size"].value = state.health.defaults.chunk_size;
      els["setting-chunk-overlap"].value = state.health.defaults.chunk_overlap;
      els["setting-top-k"].value = state.health.defaults.top_k;
      els["setting-top-k-val"].textContent = String(state.health.defaults.top_k);
      els["setting-search-mode"].value = state.health.defaults.search_mode;
      els["setting-rerank"].checked = Boolean(state.health.defaults.enable_reranking);
    }

    applyLanguageUI(prefs.language);
    switchTab("chat");
  } catch (_) {
    showToast("Failed to initialize application state.", "error");
  }
}

document.addEventListener("DOMContentLoaded", initApp);
