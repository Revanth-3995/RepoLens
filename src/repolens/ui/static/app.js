/* Offline-first RepoLens Studio Controller (zero CDN, zero DOM HTML injection). */
(function () {
  "use strict";

  const csrfMeta = document.querySelector('meta[name="repolens-csrf"]');
  const cfgMeta = document.querySelector('meta[name="repolens-config"]');
  const CSRF_TOKEN = csrfMeta ? csrfMeta.getAttribute("content") || "" : "";
  let BOOT_CFG = { version: "0.1.0", offline: false, offline_reason: "", initial_project_id: null };
  try {
    if (cfgMeta && cfgMeta.getAttribute("content")) {
      BOOT_CFG = JSON.parse(cfgMeta.getAttribute("content"));
    }
  } catch (_err) {
    /* keep defaults */
  }

  const NOISE_RE = /(^|\/)(corpus|tests\/fixtures|\.repolens_demo|\.repolens|\.repolens_ui_state)(\/|$)/;
  // Temporary presentation flag: hides AI & Config UI entry points while keeping backend intact.
  const SHOW_AI_CONFIG_UI = false;

  const state = {
    projectId: BOOT_CFG.initial_project_id || null,
    projectName: "",
    viewMode: "landing",
    isPopState: false,
    projects: [],
    intakeConfig: null,
    pendingUploadFiles: [],
    pendingZipFile: null,
    activeUploadId: null,
    activeJobId: null,
    pollTimer: null,
    lastQuestion: "",
    lastAskData: null,
    askTurns: [],
    activeChatId: null,
    sessionTarget: null,
    lastResultNodeId: null,
    treeData: null,
    knownFilePaths: new Set(),
    knownBasenameMap: new Map(),
    sourceRenderToken: 0,
    treeFilterMode: "prod",
    expandedFolders: new Set(["src", "src/repolens"]),
    historyEnabled: false,
    operatingMode: "deterministic",
    ollamaEnabled: false,
    ollamaModel: null,
    currentSource: { file: "", startLine: 1, endLine: 160, lines: [] },
    lastCardMarkdown: "",
    theme: "dark",
    activeActivity: "ask",
    activeTab: "ask",
  };

  const WORKSPACE_CTX_META = {
    "explore-hub": { group: "Explore", title: "Explore Repository", desc: "Choose a view to understand structure, architecture, and dependencies" },
    overview: { group: "Explore", title: "Overview", desc: "Deterministic repository summary, entry points, and PageRank hubs" },
    arch: { group: "Explore", title: "Architecture", desc: "Layer dependency maps, HTTP/CLI request flows, and build artifacts" },
    graph: { group: "Explore", title: "Dependency Graph", desc: "Interactive call and import neighbourhood explorer" },
    cards: { group: "Explore", title: "Comprehension Cards", desc: "Structured multi-level evidence cards from project down to single lines" },
    ask: { group: "Understand", title: "Contextual Q&A", desc: "Repository-grounded AST Q&A with context-aware follow-up questions and saved sessions" },
    "search-rag": { group: "Understand", title: "Intelligent Code Search", desc: "Hybrid code retrieval with metadata filters, explanations, and search quality evaluation" },
    wiki: { group: "Understand", title: "Documentation Explorer", desc: "Hierarchical Repository Documentation browser with dependency-based ordering" },
    docs: { group: "Understand", title: "Documentation Generator", desc: "System README, Module Documentation, Structured Code Docs, and Change Reports" },
    impact: { group: "Analyze", title: "Change Impact Analysis", desc: "High-risk files, dependency impact trace, code change impact, and outdated docs detection" },
    improve: { group: "Analyze", title: "Health & Security", desc: "Declarative static rule findings, checklist, and SARIF/Markdown export" },
    "learn-hub": { group: "Learn", title: "Learn This Codebase", desc: "Guided learning paths, interactive lessons, quizzes, and interview prep" },
    learn: { group: "Learn", title: "Guided Path", desc: "Ordered repository learning path with local persistent progress" },
    read: { group: "Learn", title: "Lessons & Read", desc: "Predict-first line, file, class, and function walkthroughs" },
    practice: { group: "Learn", title: "Practice Quiz", desc: "Adaptive spaced-repetition quiz items grounded in indexed AST facts" },
    interview: { group: "Learn", title: "Interview Prep", desc: "Role-calibrated repository walkthroughs and explain-back verification" },
    design: { group: "Learn", title: "System Design", desc: "Detected architectural building blocks mapped to system design drills" },
    settings: { group: "Settings", title: "Settings", desc: "Workspace actions, appearance, search behavior, and advanced configuration" },
    models: { group: "Settings", title: "Settings", desc: "Workspace actions, appearance, search behavior, and advanced configuration" },
  };

  function el(id) {
    return document.getElementById(id);
  }

  function clearEl(node) {
    while (node && node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function make(tag, opts) {
    const node = document.createElement(tag);
    if (!opts) return node;
    if (opts.cls) node.className = opts.cls;
    if (opts.text !== undefined && opts.text !== null) node.textContent = String(opts.text);
    if (opts.title) node.title = String(opts.title);
    if (opts.type) node.type = String(opts.type);
    return node;
  }

  let toastTimer = null;
  function showToast(msg) {
    const t = el("toast-banner");
    if (!t) return;
    t.textContent = msg;
    t.classList.remove("hidden");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.add("hidden"), 2500);
  }

  function showError(boxId, msg) {
    const box = el(boxId);
    if (!box) return;
    if (!msg) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  function formatBytes(bytes) {
    const n = Number(bytes || 0);
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
    if (n < 1024 * 1024 * 1024) return `${(n / (1024 * 1024)).toFixed(1)} MB`;
    return `${(n / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }

  function downloadBlob(filename, text, mime) {
    const blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // Safe DOM formatter for inline backticks, bold spans & file:line references (zero DOM HTML injection!)
  const KNOWN_FILE_EXT_RE = /\.(?:py|pyi|js|jsx|mjs|cjs|ts|tsx|java|go|c|h|cpp|hpp|cc|hh|rs|rb|php|cs|kt|swift|sql|sh|bash|zsh|ps1|md|mdx|rst|txt|yaml|yml|json|toml|ini|cfg|conf|css|scss|html|htm|xml|svg|lock|cmake)$/i;
  const KNOWN_SPECIAL_FILES = new Set(["dockerfile", "makefile", "procfile", "rakefile", "gemfile"]);

  function indexKnownRepoFiles(files) {
    const exact = new Set();
    const baseCounts = new Map();
    const baseFirst = new Map();
    for (const f of files || []) {
      const p = String(f.path || "").replace(/\\/g, "/").replace(/^\.\//, "").replace(/^\/+/, "");
      if (!p) continue;
      exact.add(p);
      const base = p.split("/").pop();
      if (base) {
        baseCounts.set(base, (baseCounts.get(base) || 0) + 1);
        if (!baseFirst.has(base)) baseFirst.set(base, p);
      }
    }
    const uniqueBase = new Map();
    for (const [b, cnt] of baseCounts.entries()) {
      if (cnt === 1) uniqueBase.set(b, baseFirst.get(b));
    }
    state.knownFilePaths = exact;
    state.knownBasenameMap = uniqueBase;
  }

  function resolveKnownRepoFile(candidate) {
    const raw = String(candidate || "").trim().replace(/\\/g, "/").replace(/^\.\//, "").replace(/^\/+/, "");
    if (!raw) return null;
    if (state.knownFilePaths.has(raw)) return raw;
    if (!raw.includes("/") && state.knownBasenameMap.has(raw)) {
      const baseLow = raw.toLowerCase();
      if (KNOWN_FILE_EXT_RE.test(raw) || KNOWN_SPECIAL_FILES.has(baseLow)) {
        return state.knownBasenameMap.get(raw);
      }
    }
    return null;
  }

  function makeFileRefBtn(filePath, startLine, endLine, displayTxt) {
    const isLineMode = startLine !== null && startLine !== undefined;
    const btn = make("button", {
      cls: "btn-link file-ref-link",
      type: "button",
      text: displayTxt || (isLineMode ? `${filePath}:${startLine}${endLine && endLine !== startLine ? `-${endLine}` : ""}` : filePath),
      title: isLineMode ? `Open ${filePath} at line ${startLine}` : `Open complete file ${filePath}`,
    });
    btn.addEventListener("click", () => {
      if (isLineMode) {
        const ln = Number(startLine || 1);
        const lnEnd = Number(endLine || ln);
        openSource(filePath, Math.max(1, ln - 4), lnEnd + 18, ln, lnEnd);
      } else {
        openSource(filePath, null, null, null, null);
      }
    });
    return btn;
  }

  function appendTextWithPlainFileRefs(parent, txt, onFileRef) {
    if (!txt) return;
    if (typeof onFileRef !== "function") {
      parent.appendChild(document.createTextNode(txt));
      return;
    }
    const pathRe = /(https?:\/\/[^\s)]+)|([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,10}(?::(\d+)(?:-(\d+))?)?)/g;
    let last = 0;
    let m;
    while ((m = pathRe.exec(txt)) !== null) {
      if (m.index > last) {
        parent.appendChild(document.createTextNode(txt.slice(last, m.index)));
      }
      if (m[1]) {
        parent.appendChild(document.createTextNode(m[0]));
      } else {
        const fullTok = m[0];
        const rawPath = fullTok.replace(/:(\d+)(?:-(\d+))?$/, "");
        const resolved = resolveKnownRepoFile(rawPath);
        if (m[3] && (resolved || rawPath.includes("/"))) {
          const targetPath = resolved || rawPath;
          const ln = Number(m[3] || 1);
          const lnEnd = Number(m[4] || ln);
          const btn = make("button", {
            cls: "btn-link file-ref-link",
            type: "button",
            text: fullTok,
            title: `Open ${targetPath} at line ${ln}`,
          });
          btn.addEventListener("click", () => onFileRef(targetPath, Math.max(1, ln - 4), lnEnd + 18, ln, lnEnd));
          parent.appendChild(btn);
        } else if (!m[3] && resolved) {
          const btn = make("button", {
            cls: "btn-link file-ref-link",
            type: "button",
            text: fullTok,
            title: `Open complete file ${resolved}`,
          });
          btn.addEventListener("click", () => onFileRef(resolved, null, null, null, null));
          parent.appendChild(btn);
        } else {
          parent.appendChild(document.createTextNode(fullTok));
        }
      }
      last = m.index + m[0].length;
    }
    if (last < txt.length) {
      parent.appendChild(document.createTextNode(txt.slice(last)));
    }
  }

  function appendFormattedInline(parent, text, onFileRef) {
    const raw = String(text || "");
    const re = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\.md\))/g;
    let last = 0;
    let m;
    while ((m = re.exec(raw)) !== null) {
      if (m.index > last) {
        appendTextWithPlainFileRefs(parent, raw.slice(last, m.index), onFileRef);
      }
      const tok = m[0];
      if (tok.startsWith("`") && tok.endsWith("`")) {
        const inner = tok.slice(1, -1);
        const refMatch = inner.match(/^([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(\d+)(?:-(\d+))?$/);
        const resolvedOnly = !refMatch ? resolveKnownRepoFile(inner) : null;
        if (refMatch && typeof onFileRef === "function") {
          const targetPath = resolveKnownRepoFile(refMatch[1]) || refMatch[1];
          const btn = make("button", {
            cls: "btn-link file-ref-link",
            type: "button",
            text: inner,
            title: `Open ${targetPath} at line ${refMatch[2]}`,
          });
          const ln = Number(refMatch[2] || 1);
          const lnEnd = Number(refMatch[3] || ln);
          btn.addEventListener("click", () => onFileRef(targetPath, Math.max(1, ln - 4), lnEnd + 18, ln, lnEnd));
          parent.appendChild(btn);
        } else if (resolvedOnly && typeof onFileRef === "function") {
          const btn = make("button", {
            cls: "btn-link file-ref-link",
            type: "button",
            text: inner,
            title: `Open complete file ${resolvedOnly}`,
          });
          btn.addEventListener("click", () => onFileRef(resolvedOnly, null, null, null, null));
          parent.appendChild(btn);
        } else {
          parent.appendChild(make("code", { text: inner }));
        }
      } else if (tok.startsWith("**") && tok.endsWith("**")) {
        parent.appendChild(make("strong", { text: tok.slice(2, -2) }));
      } else if (tok.startsWith("[")) {
        const lm = tok.match(/^\[([^\]]+)\]\(([^)]+\.md)\)$/);
        if (lm) {
          const linkBtn = make("button", { cls: "btn-link", type: "button", text: lm[1] });
          linkBtn.dataset.mdPage = lm[2];
          parent.appendChild(linkBtn);
        } else {
          parent.appendChild(document.createTextNode(tok));
        }
      }
      last = m.index + tok.length;
    }
    if (last < raw.length) {
      appendTextWithPlainFileRefs(parent, raw.slice(last), onFileRef);
    }
  }

  function renderMarkdownToElement(container, mdText, opts) {
    clearEl(container);
    const o = opts || {};
    const onOpenSource = o.onOpenSource || openSource;
    const onOpenWikiPage = o.onOpenWikiPage || null;
    const lines = String(mdText || "").splitlines ? String(mdText).splitlines() : String(mdText || "").split(/\r?\n/);

    let i = 0;
    let ul = null;
    let tbl = null;
    let tbody = null;

    function flushBlocks() {
      if (ul) {
        container.appendChild(ul);
        ul = null;
      }
      if (tbl) {
        container.appendChild(tbl);
        tbl = null;
        tbody = null;
      }
    }

    function wireMdLinks(node) {
      for (const b of node.querySelectorAll("button[data-md-page]")) {
        b.addEventListener("click", () => {
          if (typeof onOpenWikiPage === "function") onOpenWikiPage(b.dataset.mdPage);
        });
      }
    }

    while (i < lines.length) {
      const st = lines[i].trim();
      if (st.startsWith("```")) {
        flushBlocks();
        const codeLines = [];
        i += 1;
        while (i < lines.length && !lines[i].trim().startsWith("```")) {
          codeLines.push(lines[i]);
          i += 1;
        }
        const wrap = make("div", { cls: "md-code-wrap" });
        const pre = make("pre", { cls: "code-pre", text: codeLines.join("\n") });
        const cp = make("button", { cls: "btn-secondary btn-compact md-code-copy", type: "button", text: "Copy" });
        cp.addEventListener("click", () => {
          if (navigator.clipboard) {
            navigator.clipboard.writeText(codeLines.join("\n"));
            showToast("Copied snippet");
          }
        });
        wrap.append(cp, pre);
        container.appendChild(wrap);
        i += 1;
        continue;
      }

      if (!st) {
        flushBlocks();
        i += 1;
        continue;
      }

      const hm = st.match(/^(#{1,4})\s+(.+)$/);
      if (hm) {
        flushBlocks();
        const lvl = hm[1].length;
        const hEl = make(`h${lvl}`);
        const rawTitle = hm[2].replace(/`/g, "").trim();
        hEl.id = rawTitle.toLowerCase().replace(/[^a-z0-9-]+/g, "-").replace(/^-|-$/g, "") || `sec-${i}`;
        appendFormattedInline(hEl, hm[2], onOpenSource);
        wireMdLinks(hEl);
        container.appendChild(hEl);
        i += 1;
        continue;
      }

      if (st.startsWith("> ")) {
        flushBlocks();
        const bq = make("blockquote");
        const p = make("p");
        appendFormattedInline(p, st.slice(2), onOpenSource);
        wireMdLinks(p);
        bq.appendChild(p);
        container.appendChild(bq);
        i += 1;
        continue;
      }

      if (st.startsWith("|") && st.endsWith("|")) {
        const cells = st.slice(1, -1).split("|").map((c) => c.trim());
        if (cells.every((c) => /^[:\- ]+$/.test(c))) {
          i += 1;
          continue;
        }
        if (!tbl) {
          if (ul) {
            container.appendChild(ul);
            ul = null;
          }
          tbl = make("div", { cls: "table-scroll" });
          const innerTbl = make("table", { cls: "data-table" });
          const thead = make("thead");
          const hr = make("tr");
          for (const c of cells) {
            const th = make("th");
            appendFormattedInline(th, c, onOpenSource);
            hr.appendChild(th);
          }
          thead.appendChild(hr);
          innerTbl.appendChild(thead);
          tbody = make("tbody");
          innerTbl.appendChild(tbody);
          tbl.appendChild(innerTbl);
        } else {
          const tr = make("tr");
          for (const c of cells) {
            const td = make("td");
            appendFormattedInline(td, c, onOpenSource);
            wireMdLinks(td);
            tr.appendChild(td);
          }
          tbody.appendChild(tr);
        }
        i += 1;
        continue;
      }

      if (st.startsWith("- ") || st.startsWith("* ")) {
        if (tbl) {
          container.appendChild(tbl);
          tbl = null;
          tbody = null;
        }
        if (!ul) ul = make("ul", { cls: "stmt-list" });
        const li = make("li");
        appendFormattedInline(li, st.slice(2), onOpenSource);
        wireMdLinks(li);
        ul.appendChild(li);
        i += 1;
        continue;
      }

      flushBlocks();
      const p = make("p");
      appendFormattedInline(p, st, onOpenSource);
      wireMdLinks(p);
      container.appendChild(p);
      i += 1;
    }
    flushBlocks();
  }

  function friendlyBadge(label) {
    const map = {
      EXTRACTED_FACT: { text: "Observed in source", cls: "pill pill-safe", title: "EXTRACTED_FACT: Observed directly from parsed AST spans" },
      STATIC_INFERENCE: { text: "Static inference", cls: "pill pill-info", title: "STATIC_INFERENCE: Derived deterministically from graph rules" },
      ML_PREDICTION: { text: "Learned ranker", cls: "pill pill-muted", title: "ML_PREDICTION: Ordered by deterministic local ranker features" },
    };
    return map[label] || { text: String(label || "Fact"), cls: "pill pill-muted", title: String(label || "") };
  }

  async function apiFetch(url, opts) {
    const o = Object.assign({}, opts || {});
    const method = (o.method || "GET").toUpperCase();
    const hdrs = Object.assign({}, o.headers || {});
    if (method === "POST" || method === "PATCH" || method === "DELETE") {
      hdrs["X-RepoLens-CSRF"] = CSRF_TOKEN;
    }
    o.headers = hdrs;
    o.credentials = "same-origin";
    const resp = await fetch(url, o);
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const det = data && data.detail;
      const msg =
        (det && typeof det === "object" && (det.message || det.detail)) ||
        (typeof det === "string" ? det : null) ||
        data.error ||
        `Request failed (${resp.status})`;
      const err = new Error(String(msg));
      err.status = resp.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  // -------------------------------------------------------------------------
  // Unified Theme Integration + URL History / Deep-Link Sync
  // -------------------------------------------------------------------------
  function applyTheme(mode) {
    if (window.RepoLensTheme) {
      const res = window.RepoLensTheme.setMode(mode);
      state.theme = res.mode;
    } else {
      state.theme = mode;
    }
    const btn = el("btn-theme-toggle");
    if (btn) {
      const lbl = window.RepoLensTheme ? window.RepoLensTheme.label(state.theme) : state.theme;
      btn.textContent = `Theme: ${lbl}`;
    }
  }

  function initTheme() {
    if (window.RepoLensTheme) {
      window.RepoLensTheme.subscribe((mode) => {
        state.theme = mode;
        const btn = el("btn-theme-toggle");
        if (btn) btn.textContent = `Theme: ${window.RepoLensTheme.label(mode)}`;
      });
    } else {
      applyTheme("dark");
    }
  }

  function syncStudioUrl(replaceOnly = false) {
    if (state.isPopState || !window.history) return;
    const base = window.location.pathname.startsWith("/studio") ? "/app" : window.location.pathname || "/app";
    const qs = new URLSearchParams();
    if (state.viewMode === "landing") {
      qs.set("view", "intake");
    } else if (state.viewMode === "workspace" && state.projectId) {
      qs.set("project", state.projectId);
      if (state.activeTab) qs.set("tab", state.activeTab);
      if (state.currentSource && state.currentSource.file) {
        qs.set("file", state.currentSource.file);
        if (state.currentSource.hlStart) qs.set("line", String(state.currentSource.hlStart));
      }
    } else {
      return;
    }
    const nextUrl = `${base}?${qs.toString()}`;
    const snap = {
      viewMode: state.viewMode,
      projectId: state.projectId,
      activeTab: state.activeTab,
      file: (state.currentSource && state.currentSource.file) || "",
      line: (state.currentSource && state.currentSource.hlStart) || 1,
    };
    const curFull = `${window.location.pathname}${window.location.search}`;
    if (replaceOnly || curFull === nextUrl) {
      window.history.replaceState(snap, "", nextUrl);
    } else {
      window.history.pushState(snap, "", nextUrl);
    }
  }

  function updateWorkspaceContextBar(tabName) {
    const info = WORKSPACE_CTX_META[tabName] || {
      group: "Workspace",
      title: tabName || "Studio",
      desc: "Deterministic offline repository analysis",
    };
    if (el("ctx-project-crumb")) el("ctx-project-crumb").textContent = state.projectName || state.projectId || "Repository";
    const primary = ["overview", "explore-hub", "ask", "improve", "impact", "docs", "learn-hub"].includes(tabName);
    el("ctx-group-crumb")?.classList.toggle("hidden", primary);
    el("ctx-group-sep")?.classList.toggle("hidden", primary);
    if (el("ctx-group-crumb")) el("ctx-group-crumb").textContent = info.group;
    if (el("ctx-tool-crumb")) el("ctx-tool-crumb").textContent = info.title;
    if (el("ctx-tool-desc")) el("ctx-tool-desc").textContent = info.desc;
  }

  function setView(mode, opts) {
    state.viewMode = mode;
    el("view-landing").classList.toggle("hidden", mode !== "landing");
    el("view-progress").classList.toggle("hidden", mode !== "progress");
    el("view-workspace").classList.toggle("hidden", mode !== "workspace");
    el("workspace-top-meta").classList.toggle("hidden", mode !== "workspace");
    el("btn-settings-top")?.classList.toggle("hidden", mode !== "workspace");
    document.body.classList.toggle("in-workspace", mode === "workspace");
    if (!opts || !opts.skipHistory) {
      syncStudioUrl(Boolean(opts && opts.replace));
    }
  }

  // Activity Rail + Sub-tab Switcher
  const ACTIVITY_DEFAULT_TAB = {
    overview: "overview",
    explore: "arch",
    ask: "ask",
    docs: "wiki",
    impact: "impact",
    learn: "learn",
    settings: "settings",
  };

  function activateActivity(actName, targetTabOverride) {
    if (actName === "models") {
      actName = "settings";
      targetTabOverride = "settings";
    }
    state.activeActivity = actName;
    for (const ab of document.querySelectorAll(".activity-btn")) {
      ab.classList.toggle("active", ab.dataset.activity === actName);
    }
    for (const tb of document.querySelectorAll("button.tab-btn")) {
      tb.classList.toggle("hidden", tb.dataset.group !== actName);
    }
    const chosenTab = targetTabOverride || ACTIVITY_DEFAULT_TAB[actName] || "ask";
    switchWorkspaceTab(chosenTab);
  }

  function updateTabBarAndBackNav(grp, tabName) {
    const tabBar = el("studio-tab-bar");
    const hideTabBar = grp === "overview" || grp === "settings";
    if (tabBar) tabBar.classList.toggle("hidden", hideTabBar);

    const backBar = el("subview-back-bar");
    const backBtn = el("btn-subview-back");
    const backHint = el("subview-back-hint");
    if (backBar && backBtn) {
      const isExploreSub = false;
      const isLearnSub = false;
      backBar.classList.toggle("hidden", !(isExploreSub || isLearnSub));
      if (isExploreSub) {
        backBtn.textContent = "← Back to Explore";
        if (backHint) backHint.textContent = (WORKSPACE_CTX_META[tabName] || {}).title || "";
      } else if (isLearnSub) {
        backBtn.textContent = "← Back to Learn";
        if (backHint) backHint.textContent = (WORKSPACE_CTX_META[tabName] || {}).title || "";
      }
    }
  }

  function switchWorkspaceTab(tabName, opts) {
    if (tabName === "models") {
      tabName = "settings";
    }
    let targetBtn = document.querySelector(`button.tab-btn[data-tab='${tabName}']`);
    if (!targetBtn) {
      if (tabName) showToast(`Unknown view "${tabName}" — showing Overview`);
      tabName = "overview";
      targetBtn = document.querySelector("button.tab-btn[data-tab='overview']");
    }
    if (targetBtn) {
      const grp = targetBtn.dataset.group;
      if (grp && state.activeActivity !== grp) {
        state.activeActivity = grp;
        for (const ab of document.querySelectorAll(".activity-btn")) {
          ab.classList.toggle("active", ab.dataset.activity === grp);
        }
        for (const tb of document.querySelectorAll("button.tab-btn")) {
          tb.classList.toggle("hidden", tb.dataset.group !== grp);
        }
      }
      state.activeTab = tabName;
      setSourcePeek(false);
      if (el("view-workspace")) el("view-workspace").dataset.task = grp || "overview";
      for (const b of document.querySelectorAll(".tab-btn")) {
        b.classList.toggle("active", b === targetBtn);
      }
      for (const panel of document.querySelectorAll(".tab-panel")) {
        const isTarget = panel.id === `tab-${tabName}`;
        panel.classList.toggle("active", isTarget);
        panel.classList.toggle("hidden", !isTarget);
      }
      updateTabBarAndBackNav(grp, tabName);
      updateWorkspaceContextBar(tabName);
      if (tabName === "graph") loadNeighbourhood();
      if (tabName === "cards") loadCardView();
      document.dispatchEvent(new CustomEvent("repolens:tab-activated", { detail: { tab: tabName } }));
      if (!opts || !opts.skipHistory) {
        syncStudioUrl(Boolean(opts && opts.replace));
      }
    }
  }

  function updateOperatingModeIndicator(healthLike) {
    if (!healthLike) return;
    state.operatingMode = healthLike.operating_mode || (healthLike.llm ? "local_llm" : "deterministic");
    state.ollamaEnabled = Boolean(healthLike.llm || (healthLike.ollama && healthLike.ollama.enabled));
    state.ollamaModel = healthLike.ollama_model || (healthLike.ollama && healthLike.ollama.selected_model) || null;

    const pill = el("mode-indicator-pill");
    const settingsBadge = el("settings-mode-badge");
    let pillCls = "pill pill-safe";
    let pillText = "Static · Zero AI";
    if (state.operatingMode === "local_llm" && state.ollamaModel) {
      pillCls = "pill pill-llm";
      pillText = `Local AI · ${state.ollamaModel}`;
    } else if (state.operatingMode === "retrieval") {
      pillCls = "pill pill-info";
      pillText = "Hybrid Search";
    }
    if (pill) {
      pill.className = pillCls;
      pill.textContent = pillText;
    }
    if (settingsBadge) {
      settingsBadge.className = pillCls;
      settingsBadge.textContent = pillText;
    }
    el("btn-ask-ollama")?.classList.toggle("hidden", !state.ollamaEnabled);
    el("btn-docs-polish")?.classList.toggle("hidden", !state.ollamaEnabled);

    // Sync ranker availability cleanly
    const systems = healthLike.retrieval_systems || [];
    const sysSel = el("system-select");
    if (sysSel && systems.length) {
      const mapAvail = new Map(systems.map((s) => [s.id.toLowerCase(), s]));
      for (const opt of sysSel.options) {
        const info = mapAvail.get(opt.value.toLowerCase());
        if (info) {
          opt.disabled = !info.available;
        }
      }
    }
  }

  // -------------------------------------------------------------------------
  // Landing & Recent Projects
  // -------------------------------------------------------------------------
  async function refreshProjects() {
    try {
      const data = await apiFetch("/api/v1/projects");
      state.projects = data.projects || [];
      if (el("btn-clear-projects")) el("btn-clear-projects").disabled = !state.projects.length;
      el("disk-usage-label").textContent = `Managed disk usage: ${formatBytes(data.total_disk_bytes || 0)}`;
      renderRecentProjects();
      syncTopProjectSwitcher();
    } catch (_err) {
      /* ignore */
    }
  }

  function syncTopProjectSwitcher() {
    const sel = el("top-project-select");
    const resumeBtn = el("btn-resume-latest");
    const readyProjects = (state.projects || []).filter((p) => p.status === "ready");
    if (resumeBtn) {
      if (readyProjects.length) {
        resumeBtn.textContent = `Resume ${readyProjects[0].name} →`;
        resumeBtn.classList.remove("hidden");
      } else {
        resumeBtn.classList.add("hidden");
      }
    }
    if (!sel) return;
    clearEl(sel);
    for (const p of readyProjects) {
      const opt = make("option", { text: p.name });
      opt.value = p.id;
      if (state.projectId === p.id) opt.selected = true;
      sel.appendChild(opt);
    }
    const addOpt = make("option", { text: "+ Add / Switch Repository…" });
    addOpt.value = "__intake__";
    sel.appendChild(addOpt);
  }

  function renderRecentProjects() {
    const container = el("recent-projects-list");
    clearEl(container);
    if (!state.projects.length) {
      const empty = make("div", { cls: "proj-empty-state" });
      empty.appendChild(
        make("p", {
          cls: "small-note",
          text: "No indexed repositories yet. Explore the bundled sample above, upload a project folder/archive, or index a local directory below.",
        })
      );
      container.appendChild(empty);
      return;
    }

    for (const p of state.projects) {
      const card = make("article", { cls: "proj-card" });

      const head = make("div", { cls: "proj-card-head" });
      const titleWrap = make("div", { cls: "proj-card-title-wrap" });
      titleWrap.appendChild(make("strong", { cls: "proj-card-title", text: p.name, title: p.name }));
      head.appendChild(titleWrap);
      head.appendChild(make("span", { cls: "pill pill-source", text: p.source_type || "local" }));
      card.appendChild(head);

      const langs = p.languages || [];
      const langSummary = langs.length > 4 ? `${langs.slice(0, 3).join(", ")} +${langs.length - 3}` : langs.join(", ");
      const metrics = make("div", { cls: "proj-card-metrics", title: langs.join(", ") });
      metrics.appendChild(make("span", { cls: "proj-stat-lang", text: langSummary || "polyglot" }));
      metrics.appendChild(make("span", { cls: "proj-stat-dot", text: "·" }));
      metrics.appendChild(make("span", { cls: "proj-stat", text: `${(p.files_count || 0).toLocaleString()} files` }));
      metrics.appendChild(make("span", { cls: "proj-stat-dot", text: "·" }));
      metrics.appendChild(make("span", { cls: "proj-stat", text: `${(p.functions_count || 0).toLocaleString()} functions` }));
      metrics.appendChild(make("span", { cls: "proj-stat-dot", text: "·" }));
      metrics.appendChild(make("span", { cls: "proj-stat", text: formatBytes(p.disk_bytes) }));
      card.appendChild(metrics);

      const pathLabel =
        p.source_detail ||
        (p.source_type === "demo" ? "Bundled sample repository (src/repolens/demo_repo)" : "Local managed snapshot");
      const pathBox = make("div", { cls: "proj-card-path", text: pathLabel, title: pathLabel });
      card.appendChild(pathBox);

      if (p.schema_mismatch) {
        card.appendChild(
          make("div", {
            cls: "inline-warn",
            text: "Schema version changed — click Re-index after opening.",
          })
        );
      }

      const actions = make("div", { cls: "proj-card-actions" });
      const btnOpen = make("button", { cls: "btn-primary proj-open-btn", text: "Open workspace", type: "button" });
      btnOpen.addEventListener("click", () => openProject(p.id));

      const secGroup = make("div", { cls: "proj-card-sec-actions" });
      const btnRen = make("button", { cls: "btn-secondary proj-sec-btn", text: "Rename", type: "button" });
      btnRen.addEventListener("click", async () => {
        const nextName = window.prompt("Rename project:", p.name);
        if (!nextName || !nextName.trim()) return;
        await apiFetch(`/api/v1/projects/${encodeURIComponent(p.id)}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: nextName.trim() }),
        });
        await refreshProjects();
      });
      const btnDel = make("button", { cls: "btn-secondary proj-sec-btn btn-danger-ghost", text: "Delete", type: "button" });
      btnDel.addEventListener("click", async () => {
        if (!window.confirm(`Delete the indexed project "${p.name}" and its saved data? Local source files will be preserved.`)) return;
        await apiFetch(`/api/v1/projects/${encodeURIComponent(p.id)}`, { method: "DELETE" });
        if (state.projectId === p.id) state.projectId = null;
        await refreshProjects();
      });

      secGroup.append(btnRen, btnDel);
      actions.append(btnOpen, secGroup);
      card.appendChild(actions);
      container.appendChild(card);
    }
  }

  async function openProject(projectId, opts) {
    const res = await apiFetch(`/api/v1/projects/${encodeURIComponent(projectId)}/open`, {
      method: "POST",
    });
    if (res.project.status !== "ready") {
      // Project is still indexing — wait briefly for active job instead of triggering 409 on /tree & /stats
      for (let attempt = 0; attempt < 40; attempt++) {
        await new Promise((r) => setTimeout(r, 250));
        const pList = await apiFetch("/api/v1/projects").catch(() => ({ projects: [] }));
        const found = (pList.projects || []).find((x) => x.id === projectId);
        if (found && found.status === "ready") {
          res.project = found;
          break;
        }
      }
      if (res.project.status !== "ready") {
        setView("landing", { replace: true });
        await refreshProjects();
        showToast("Repository is still indexing — resume once status shows ready.");
        return;
      }
    }
    state.projectId = res.project.id;
    state.projectName = res.project.name || projectId;
    state.sessionTarget = null;
    state.askTurns = [];
    state.activeChatId = null;
    state.currentSource = { file: "", startLine: 1, endLine: 160, lines: [] };
    el("view-workspace")?.classList.add("hide-right");
    el("pane-right")?.classList.remove("drawer-open");
    updateSourceButtons();
    renderAskThread();
    await refreshProjects();
    await enterWorkspace(res.project, opts);
  }

  // -------------------------------------------------------------------------
  // Upload / Local / GitHub Intake Flows
  // -------------------------------------------------------------------------
  function isSkippedUploadFile(relPath) {
    if (!state.intakeConfig) return false;
    const parts = relPath.replace(/\\/g, "/").split("/");
    const skipDirs = new Set(state.intakeConfig.skip_dirs || []);
    for (let i = 0; i < parts.length - 1; i++) {
      if (skipDirs.has(parts[i])) return true;
    }
    const base = (parts[parts.length - 1] || "").toLowerCase();
    if ((state.intakeConfig.skip_filenames || []).some((fn) => fn.toLowerCase() === base)) return true;
    return (state.intakeConfig.skip_suffixes || []).some((ext) => base.endsWith(ext));
  }

  function updateUploadPreview() {
    showError("upload-error", "");
    const includeAll = el("upload-include-all").checked;
    const files = state.pendingUploadFiles || [];
    const zipF = state.pendingZipFile;

    if (zipF) {
      el("upload-preview-box").classList.remove("hidden");
      el("upload-summary-text").textContent = `Ready to upload archive ${zipF.name} (${formatBytes(zipF.size)}).`;
      return;
    }
    if (!files.length) {
      el("upload-preview-box").classList.add("hidden");
      return;
    }
    let keptCnt = 0;
    let keptBytes = 0;
    let skippedCnt = 0;
    for (const item of files) {
      if (!includeAll && isSkippedUploadFile(item.relPath)) skippedCnt += 1;
      else {
        keptCnt += 1;
        keptBytes += item.file.size;
      }
    }
    el("upload-preview-box").classList.remove("hidden");
    el("upload-summary-text").textContent =
      `Uploading ${keptCnt.toLocaleString()} file(s) (${formatBytes(keptBytes)}). Skipped ${skippedCnt.toLocaleString()} heavy/ignored file(s).`;
  }

  async function collectDirectoryFiles(dirHandle, prefix, out) {
    for await (const entry of dirHandle.values()) {
      const rel = prefix ? `${prefix}/${entry.name}` : entry.name;
      if (entry.kind === "directory") {
        if ([".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache"].includes(entry.name)) continue;
        await collectDirectoryFiles(entry, rel, out);
      } else if (entry.kind === "file") {
        const file = await entry.getFile();
        out.push({ relPath: rel, file });
      }
    }
  }

  function handleSelectedFolderFiles(fileList) {
    state.pendingZipFile = null;
    state.pendingUploadFiles = Array.from(fileList || []).map((f) => ({ relPath: f.webkitRelativePath || f.name, file: f }));
    updateUploadPreview();
  }

  async function startUploadFlow() {
    showError("upload-error", "");
    try {
      if (state.pendingZipFile) {
        const fd = new FormData();
        fd.append("project_name", state.pendingZipFile.name.replace(/\.zip$/i, ""));
        fd.append("file", state.pendingZipFile, state.pendingZipFile.name);
        const res = await apiFetch("/api/v1/intake/upload/zip", { method: "POST", body: fd });
        state.pendingZipFile = null;
        updateUploadPreview();
        startJobMonitor(res.project, res.job);
        return;
      }

      const includeAll = el("upload-include-all").checked;
      const toSend = state.pendingUploadFiles.filter((x) => includeAll || !isSkippedUploadFile(x.relPath));
      if (!toSend.length) {
        showError("upload-error", "No files selected to upload.");
        return;
      }
      const firstRoot = (toSend[0].relPath || "").split("/")[0] || "uploaded-project";
      const begun = await apiFetch("/api/v1/intake/upload/begin", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_name: firstRoot }),
      });
      state.activeUploadId = begun.upload_id;
      const BATCH_MAX = 40;
      for (let i = 0; i < toSend.length; i += BATCH_MAX) {
        const fd = new FormData();
        fd.append("upload_id", state.activeUploadId);
        for (const item of toSend.slice(i, i + BATCH_MAX)) {
          fd.append("rel_paths", item.relPath);
          fd.append("files", item.file, item.file.name);
        }
        await apiFetch("/api/v1/intake/upload/batch", { method: "POST", body: fd });
      }
      const finished = await apiFetch("/api/v1/intake/upload/finish", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ upload_id: state.activeUploadId }),
      });
      state.activeUploadId = null;
      state.pendingUploadFiles = [];
      updateUploadPreview();
      startJobMonitor(finished.project, finished.job);
    } catch (err) {
      showError("upload-error", err.message);
    }
  }

  async function scanLocalInput() {
    showError("local-error", "");
    const p = el("input-local-path").value.trim();
    if (!p) {
      showError("local-error", "Type or browse to a folder or file path first.");
      return null;
    }
    try {
      const scan = await apiFetch("/api/v1/intake/local/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: p }),
      });
      el("local-scan-box").classList.remove("hidden");
      const langs = Object.entries(scan.languages || {}).map(([k, v]) => `${k}: ${v}`).join(", ");
      el("local-scan-summary").textContent =
        `${scan.total_files.toLocaleString()} files (${formatBytes(scan.total_bytes)}) · skipped ${scan.skipped_count.toLocaleString()} · ${langs || "none"}`;
      el("local-confirm-wrap").classList.toggle("hidden", !scan.requires_confirmation);
      return scan;
    } catch (err) {
      showError("local-error", err.message);
      return null;
    }
  }

  async function openLocalInput() {
    showError("local-error", "");
    const p = el("input-local-path").value.trim();
    if (!p) {
      showError("local-error", "Please specify a folder or file path.");
      return;
    }
    try {
      const res = await apiFetch("/api/v1/intake/local/open", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: p, confirmed: el("local-confirm-large").checked }),
      });
      startJobMonitor(res.project, res.job);
    } catch (err) {
      if (err.status === 409) {
        await scanLocalInput();
        showError("local-error", "Folder exceeds threshold; check confirmation box and retry.");
      } else {
        showError("local-error", err.message);
      }
    }
  }

  function applyOfflineBanner(offline, reason) {
    el("offline-pill").classList.toggle("hidden", !offline);
    const ghCard = el("card-github");
    if (!ghCard) return;
    if (offline) {
      ghCard.classList.add("card-disabled");
      el("gh-enabled-body")?.classList.add("hidden");
      const banner = el("gh-disabled-banner");
      if (banner) {
        banner.classList.remove("hidden");
        banner.textContent = reason || "GitHub import is disabled in offline mode.";
        const fallback = make("button", { cls: "btn-secondary", type: "button", text: "Use ZIP upload" });
        fallback.addEventListener("click", () => document.querySelector('[data-intake-source="upload"]')?.click());
        banner.appendChild(fallback);
      }
      const badge = el("gh-mode-badge");
      if (badge) badge.textContent = "Disabled (offline)";
    } else {
      ghCard.classList.remove("card-disabled");
      el("gh-enabled-body")?.classList.remove("hidden");
      el("gh-disabled-banner")?.classList.add("hidden");
    }
  }

  let ghOAuthConfigured = false;
  let ghRepoPage = 1;

  function handleGitHubOAuthRedirectParams() {
    const qp = new URLSearchParams(window.location.search || "");
    const ghErr = qp.get("gh_error");
    const ghConn = qp.get("gh_connected");
    if (!ghErr && !ghConn) return;
    if (ghErr) {
      const msgMap = {
        access_denied: "GitHub authorization was cancelled.",
        invalid_state: "GitHub sign-in session expired or could not be verified. Please try again.",
        oauth_not_configured: "GitHub OAuth is not configured on this server (set REPOLENS_GITHUB_CLIENT_ID and REPOLENS_GITHUB_CLIENT_SECRET), or use an access token below.",
      };
      showError("gh-error", msgMap[ghErr] || `GitHub authentication failed (${ghErr}).`);
      if (ghErr === "oauth_not_configured") {
        const patDet = el("gh-pat-fallback");
        if (patDet) patDet.open = true;
      }
    } else if (ghConn) {
      showError("gh-error", "");
    }
    qp.delete("gh_error");
    qp.delete("gh_connected");
    const cleanQs = qp.toString();
    const nextUrl = window.location.pathname + (cleanQs ? `?${cleanQs}` : "");
    window.history.replaceState(window.history.state, "", nextUrl);
  }

  async function refreshGitHubAuthStatus() {
    if (BOOT_CFG.offline || !el("card-github")) return;
    handleGitHubOAuthRedirectParams();
    try {
      const st = await apiFetch("/api/v1/intake/github/status");
      ghOAuthConfigured = Boolean(st.oauth_configured);
      const signed = Boolean(st.signed_in);
      el("gh-signed-out-box")?.classList.toggle("hidden", signed);
      el("gh-signed-in-box")?.classList.toggle("hidden", !signed);
      if (!signed) {
        el("gh-ref-panel")?.classList.add("hidden");
      }
      if (signed) {
        const loginEl = el("gh-user-login");
        if (loginEl) loginEl.textContent = `@${st.user_login || "authenticated"}`;
        ghRepoPage = 1;
        await loadGitHubUserRepos(false);
      }
    } catch (_err) {
      /* ignore */
    }
  }

  async function loadGitHubUserRepos(append = false) {
    const q = (el("input-gh-repo-filter")?.value || "").trim();
    const vis = (el("gh-visibility-filter")?.value || "all").trim();
    const list = el("gh-repos-list");
    const moreBtn = el("btn-gh-load-more");
    if (!list) return;
    if (!append) {
      ghRepoPage = 1;
      clearEl(list);
    }
    try {
      const res = await apiFetch(
        `/api/v1/intake/github/repos?q=${encodeURIComponent(q)}&visibility=${encodeURIComponent(vis)}&page=${ghRepoPage}&per_page=20`
      );
      const repos = res.repos || [];
      if (!append && repos.length === 0) {
        list.appendChild(make("li", { cls: "small-note", text: "No matching repositories found." }));
      }
      for (const r of repos) {
        const li = make("li");
        const btn = make("button", { cls: "gh-repo-item", type: "button" });
        const head = make("div", { cls: "gh-repo-head" });
        head.appendChild(make("span", { cls: "gh-repo-name", text: r.full_name }));
        head.appendChild(
          make("span", {
            cls: r.private ? "pill pill-warn" : "pill pill-safe",
            text: r.private ? "Private" : "Public",
          })
        );
        btn.appendChild(head);
        if (r.description) {
          btn.appendChild(make("span", { cls: "gh-repo-desc", text: r.description }));
        }
        const meta = make("div", { cls: "gh-repo-meta-row" });
        if (r.owner) meta.appendChild(make("span", { text: `Owner: ${r.owner}` }));
        if (r.language) meta.appendChild(make("span", { text: r.language }));
        if (r.updated_at) {
          const dt = r.updated_at.slice(0, 10);
          meta.appendChild(make("span", { text: `Updated ${dt}` }));
        }
        btn.appendChild(meta);
        btn.addEventListener("click", () => {
          el("input-gh-url").value = r.full_name;
          inspectGitHubUrl();
        });
        li.appendChild(btn);
        list.appendChild(li);
      }
      if (moreBtn) {
        moreBtn.classList.toggle("hidden", !res.has_more);
      }
    } catch (err) {
      showError("gh-error", err.message);
    }
  }

  async function inspectGitHubUrl() {
    showError("gh-error", "");
    const raw = (el("input-gh-url")?.value || "").trim();
    if (!raw) {
      showError("gh-error", "Select a GitHub repository first.");
      return;
    }
    try {
      const info = await apiFetch("/api/v1/intake/github/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: raw }),
      });
      el("gh-signed-in-box")?.classList.add("hidden");
      el("gh-ref-panel")?.classList.remove("hidden");
      if (el("gh-confirm-name")) el("gh-confirm-name").textContent = info.full_name || `${info.owner}/${info.repo}`;
      if (el("gh-confirm-vis")) {
        el("gh-confirm-vis").textContent = info.private ? "Private" : "Public";
        el("gh-confirm-vis").className = info.private ? "pill pill-warn" : "pill pill-safe";
      }
      if (el("gh-repo-meta")) {
        el("gh-repo-meta").textContent = `Owner: ${info.owner} · Default branch: ${info.default_branch} · Size: ${(info.size_kb / 1024).toFixed(1)} MB`;
      }
      const sel = el("gh-branch-select");
      clearEl(sel);
      const refs = Array.from(new Set([info.parsed_ref, info.default_branch].concat(info.branches || [], info.tags || []))).filter(Boolean);
      for (const r of refs) {
        const opt = make("option", { text: r });
        opt.value = r;
        if (r === (info.parsed_ref || info.default_branch)) opt.selected = true;
        sel.appendChild(opt);
      }
      sel.dataset.owner = info.owner;
      sel.dataset.repo = info.repo;
    } catch (err) {
      showError("gh-error", err.message);
    }
  }

  // -------------------------------------------------------------------------
  // Progress Screen Polling
  // -------------------------------------------------------------------------
  function startJobMonitor(project, job, opts) {
    state.projectId = project.id;
    state.activeJobId = job ? job.job_id : null;
    state.pendingAutoTab = (opts && opts.autoTab) || null;
    if (!job) {
      enterWorkspace(project);
      return;
    }
    setView("progress", { skipHistory: true });
    el("prog-title").textContent = `Indexing ${project.name}`;
    el("prog-complete-box").classList.add("hidden");
    el("prog-error-box").classList.add("hidden");
    renderJobState(job);
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollTimer = setInterval(pollActiveJob, 400);
  }

  async function pollActiveJob() {
    if (!state.activeJobId) return;
    try {
      const job = await apiFetch(`/api/v1/jobs/${encodeURIComponent(state.activeJobId)}`);
      renderJobState(job);
      if (job.finished) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
        await refreshProjects();
        if (job.stage === "ready") {
          const tgtTab = state.pendingAutoTab || "overview";
          state.pendingAutoTab = null;
          await openProject(state.projectId, { replace: true });
          switchWorkspaceTab(tgtTab, { replace: true });
        }
      }
    } catch (err) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
      state.pendingAutoTab = null;
      showError("prog-error-box", err.message);
    }
  }

  function renderJobState(job) {
    el("prog-stage-badge").textContent = job.stage;
    el("prog-status-msg").textContent = job.status_message || "";
    el("prog-bar-fill").style.width = `${job.stage === "ready" ? 100 : Math.max(5, Number(job.percent || 0))}%`;
    el("btn-prog-cancel").classList.toggle("hidden", Boolean(job.finished || ["ready", "failed", "cancelled"].includes(job.stage)));
    el("prog-counters").textContent =
      `Seen ${job.files_seen || 0} · Parsed ${job.files_parsed || 0} · Partial ${job.files_partial || 0} · Skipped ${job.files_skipped || 0}`;
    const etaTxt = job.eta_s !== null && job.eta_s !== undefined ? ` · ETA: ~${job.eta_s}s` : "";
    el("prog-timing").textContent = `Elapsed: ${Number(job.elapsed_s || 0).toFixed(1)}s${etaTxt}`;

    const logList = el("prog-logs-list");
    clearEl(logList);
    for (const line of job.logs || []) {
      logList.appendChild(make("li", { text: line }));
    }

    if (job.stage === "ready") {
      el("prog-complete-box").classList.remove("hidden");
      el("prog-complete-summary").textContent = job.summary_text || "Indexing complete.";
      const wList = el("prog-warnings-list");
      clearEl(wList);
      for (const w of job.warnings || []) {
        wList.appendChild(make("li", { text: w }));
      }
    } else if (job.stage === "failed" || job.stage === "cancelled") {
      showError("prog-error-box", job.error_message || `Job ${job.stage}.`);
    }
  }

  // -------------------------------------------------------------------------
  // Studio Workspace Entry + Collapsible Folder Tree
  // -------------------------------------------------------------------------
  async function enterWorkspace(project, opts) {
    state.projectId = project.id;
    state.projectName = project.name || project.id;
    setView("workspace", { skipHistory: true });
    switchWorkspaceTab("overview", { skipHistory: true });
    if (!opts?.skipHistory) syncStudioUrl(Boolean(opts?.replace));
    el("top-proj-name").textContent = project.name;
    el("top-proj-name").title = `${project.name} (${project.source_type})`;
    el("top-proj-source").textContent = project.source_type;
    updateWorkspaceContextBar(state.activeTab);
    syncTopProjectSwitcher();
    const langs = project.languages || [];
    const lBadge = el("top-proj-langs");
    if (lBadge) {
      lBadge.textContent = `${langs.length}L · ${project.files_count || 0}f`;
      lBadge.title = `Languages (${langs.length}): ${langs.join(", ") || "none"} · ${project.files_count || 0} files`;
    }
    el("stale-banner-pill").classList.add("hidden");

    const ev = el("edge-view-select").value || "native";
    try {
      const [treeResp, exResp, statsResp] = await Promise.all([
        apiFetch(`/api/v1/projects/${encodeURIComponent(project.id)}/tree?edge_view=${encodeURIComponent(ev)}`),
        apiFetch(`/api/v1/projects/${encodeURIComponent(project.id)}/examples?edge_view=${encodeURIComponent(ev)}`),
        apiFetch(`/api/v1/projects/${encodeURIComponent(project.id)}/stats?edge_view=${encodeURIComponent(ev)}`),
      ]);
      if (state.projectId !== project.id) return;
      state.treeData = treeResp;
      indexKnownRepoFiles(treeResp.files || []);
      renderFileTree(treeResp.files || []);
      renderExampleChips(exResp.examples || []);
      renderOverviewCard(statsResp.card);
      await refreshSavedChatsList();

      // Populate RAG language dropdown cleanly
      const langSel = el("rag-filter-lang");
      if (langSel) {
        clearEl(langSel);
        const allO = make("option", { text: "All languages" });
        allO.value = "";
        langSel.appendChild(allO);
        for (const lg of langs) {
          const o = make("option", { text: lg });
          o.value = lg;
          langSel.appendChild(o);
        }
      }

      document.dispatchEvent(new CustomEvent("repolens:project-entered", { detail: { projectId: project.id } }));

      apiFetch(`/api/v1/projects/${encodeURIComponent(project.id)}/staleness`)
        .then((st) => {
          const pill = el("stale-banner-pill");
          if (pill && st && st.stale) {
            const cnt = (st.modified_files || []).length + (st.missing_files || []).length;
            pill.textContent = `${cnt} changed · Diff`;
            pill.classList.remove("hidden");
          }
        })
        .catch(() => null);
    } catch (err) {
      el("ask-empty-state").textContent = err.message;
    }
  }

  function renderExampleChips(examples) {
    const row = el("example-chips");
    clearEl(row);
    for (const q of examples) {
      const btn = make("button", { cls: "chip-btn", text: q, type: "button" });
      btn.addEventListener("click", () => {
        el("ask-input").value = q;
        runAsk(q);
      });
      row.appendChild(btn);
    }
  }

  function buildFolderNodeTree(files) {
    const root = { name: ".", path: "", folders: new Map(), files: [] };
    for (const f of files) {
      const parts = f.path.split("/");
      let cur = root;
      let acc = "";
      for (let i = 0; i < parts.length - 1; i++) {
        const seg = parts[i];
        acc = acc ? `${acc}/${seg}` : seg;
        if (!cur.folders.has(seg)) {
          cur.folders.set(seg, { name: seg, path: acc, folders: new Map(), files: [] });
        }
        cur = cur.folders.get(seg);
      }
      cur.files.push(f);
    }
    return root;
  }

  function renderFolderChildrenDOM(parentEl, node, filterTxt, expandedActiveFile) {
    const folderNames = Array.from(node.folders.keys()).sort();
    for (const fn of folderNames) {
      const sub = node.folders.get(fn);
      const grp = make("div", { cls: "tree-folder-group" });
      const isOpen = Boolean(filterTxt) || state.expandedFolders.has(sub.path);
      const btn = make("button", { cls: "tree-folder-btn", type: "button" });
      btn.appendChild(make("span", { text: `${isOpen ? "▾" : "▸"} ${sub.name}/` }));
      grp.appendChild(btn);

      const childWrap = make("div", { cls: isOpen ? "tree-folder-children" : "tree-folder-children hidden" });
      btn.addEventListener("click", () => {
        if (state.expandedFolders.has(sub.path)) {
          state.expandedFolders.delete(sub.path);
        } else {
          state.expandedFolders.add(sub.path);
        }
        const nowOpen = state.expandedFolders.has(sub.path);
        btn.firstChild.textContent = `${nowOpen ? "▾" : "▸"} ${sub.name}/`;
        childWrap.classList.toggle("hidden", !nowOpen);
        if (nowOpen && !childWrap.childElementCount) {
          renderFolderChildrenDOM(childWrap, sub, filterTxt, expandedActiveFile);
        }
      });

      if (isOpen) {
        renderFolderChildrenDOM(childWrap, sub, filterTxt, expandedActiveFile);
      }
      grp.appendChild(childWrap);
      parentEl.appendChild(grp);
    }

    for (const f of node.files) {
      const fName = f.path.split("/").pop();
      const fBtn = make("button", {
        cls: state.currentSource.file === f.path ? "tree-file-btn active" : "tree-file-btn",
        type: "button",
      });
      fBtn.appendChild(make("span", { text: fName, title: f.path }));
      fBtn.appendChild(make("span", { cls: "small-note", text: f.symbols.length ? `${f.symbols.length}` : f.language }));
      fBtn.addEventListener("click", () => openSource(f.path, null, null));
      parentEl.appendChild(fBtn);

      if (filterTxt || expandedActiveFile === f.path) {
        for (const s of (f.symbols || []).slice(0, 25)) {
          if (filterTxt && !s.name.toLowerCase().includes(filterTxt) && !f.path.toLowerCase().includes(filterTxt)) {
            continue;
          }
          const sBtn = make("button", {
            cls: "tree-sym-btn",
            type: "button",
            text: `${s.kind === "class" ? "cls" : "fn"} ${s.name} :${s.start_line}`,
          });
          sBtn.addEventListener("click", () => {
            state.sessionTarget = s.id;
            openSource(f.path, Math.max(1, s.start_line - 3), (s.end_line || s.start_line) + 12, s.start_line, s.end_line);
            loadNeighbourhood(s.id);
          });
          parentEl.appendChild(sBtn);
        }
      }
    }
  }

  function renderFileTree(files) {
    const box = el("file-tree");
    clearEl(box);
    const filterTxt = (el("tree-filter").value || "").trim().toLowerCase();
    const mode = state.treeFilterMode || "prod";
    const kept = [];
    let visibleSyms = 0;

    for (const f of files) {
      if (mode === "partial" && f.parse_status !== "partial") continue;
      if (mode === "tests" && !f.is_test) continue;
      if (mode === "prod" && (f.is_test || NOISE_RE.test(f.path))) continue;

      const matchingSyms = (f.symbols || []).filter(
        (s) => !filterTxt || s.name.toLowerCase().includes(filterTxt) || f.path.toLowerCase().includes(filterTxt)
      );
      if (filterTxt && !f.path.toLowerCase().includes(filterTxt) && !matchingSyms.length) {
        continue;
      }
      kept.push(f);
      visibleSyms += (f.symbols || []).length;
    }

    const rootTree = buildFolderNodeTree(kept);
    renderFolderChildrenDOM(box, rootTree, filterTxt, state.currentSource.file);
    const badge = el("tree-counts-badge");
    if (badge) badge.textContent = `${kept.length} files · ${visibleSyms} syms`;
  }

  // -------------------------------------------------------------------------
  // Saved Chats & Conversational Ask + Streaming Local Ollama
  // -------------------------------------------------------------------------
  async function refreshSavedChatsList() {
    if (!state.projectId) return;
    const listBox = el("saved-chats-list");
    if (!listBox) return;
    try {
      const res = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/chats`);
      clearEl(listBox);
      const chats = res.chats || [];
      if (!chats.length) {
        listBox.appendChild(make("p", { cls: "small-note", text: "No saved sessions yet." }));
        return;
      }
      for (const ch of chats) {
        const row = make("div", { cls: "btn-row" });
        const b = make("button", {
          cls: ch.chat_id === state.activeChatId ? "nav-item-btn active" : "nav-item-btn",
          type: "button",
          text: `${ch.title} (${ch.turns})`,
        });
        b.addEventListener("click", () => loadSavedChat(ch.chat_id));
        const del = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "×", title: "Delete saved chat" });
        del.addEventListener("click", async () => {
          await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/chats/${encodeURIComponent(ch.chat_id)}`, {
            method: "DELETE",
          });
          if (state.activeChatId === ch.chat_id) state.activeChatId = null;
          await refreshSavedChatsList();
        });
        row.append(b, del);
        listBox.appendChild(row);
      }
    } catch (_err) {
      /* ignore */
    }
  }

  async function loadSavedChat(chatId) {
    if (!state.projectId) return;
    const data = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/chats/${encodeURIComponent(chatId)}`);
    state.activeChatId = data.chat_id;
    state.askTurns = data.messages || [];
    renderAskThread();
    if (state.askTurns.length) {
      const latest = state.askTurns[state.askTurns.length - 1];
      state.lastQuestion = latest.question;
      if (latest.response) {
        state.lastAskData = latest.response;
        renderAskResponse(latest.response);
      }
    }
    await refreshSavedChatsList();
  }

  async function saveCurrentChat() {
    if (!state.projectId || !state.askTurns.length) return;
    const cid = state.activeChatId || `chat_${Date.now()}`;
    const title = state.askTurns[0].question.slice(0, 42) || "Repository Session";
    const compactTurns = state.askTurns.map((t) => ({
      question: t.question,
      timestamp: t.timestamp,
      summary: t.response ? t.response.answer_summary : "",
      resolved_target: t.response && t.response.selected_symbol ? t.response.selected_symbol.qualified_name : null,
      response: t.response,
    }));
    const saved = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/chats`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: cid, title, messages: compactTurns }),
    });
    state.activeChatId = saved.chat_id;
    showToast("Saved chat session to local learn.db");
    await refreshSavedChatsList();
  }

  function renderAskThread() {
    const box = el("ask-thread");
    const btnSave = el("btn-ask-save");
    const btnMd = el("btn-ask-export-md");
    const btnJson = el("btn-ask-export-json");
    const btnClr = el("btn-ask-clear");
    if (!box) return;
    clearEl(box);

    const hasTurns = state.askTurns.length > 0;
    box.classList.toggle("hidden", state.askTurns.length <= 1);
    btnSave?.classList.toggle("hidden", !hasTurns);
    btnMd?.classList.toggle("hidden", !hasTurns);
    btnJson?.classList.toggle("hidden", !hasTurns);
    btnClr?.classList.toggle("hidden", !hasTurns);

    const prior = state.askTurns.slice(0, -1);
    for (const turn of prior) {
      const card = make("div", { cls: "thread-turn" });
      card.appendChild(make("div", { cls: "thread-q", text: `Q: ${turn.question}` }));
      const resp = turn.response || {};
      const aTxt = resp.answer_summary || turn.summary || "";
      card.appendChild(make("div", { cls: "thread-a", text: `[${resp.intent || "answer"} · ${resp.system_used || "static"}] ${aTxt}` }));
      box.appendChild(card);
    }
  }

  async function runAsk(question, extraOpts) {
    if (!state.projectId || !question.trim()) return;
    const opts = extraOpts || {};
    state.lastQuestion = question.trim();
    const historyCtx = state.askTurns.slice(-4).map((t) => {
      const resp = t.response || {};
      const sel = resp.selected_symbol || null;
      const dCallers = (resp.sections && resp.sections.execution_flow && resp.sections.execution_flow.direct_callers)
        || (resp.sections && resp.sections.direction === "incoming" && resp.sections.resolved_items)
        || [];
      const firstCaller = dCallers[0] ? (dCallers[0].name || dCallers[0].src_label || null) : null;
      return {
        question: t.question,
        summary: resp.answer_summary || "",
        resolved_target: sel ? (sel.qualified_name || sel.name || null) : null,
        primary_caller: firstCaller,
      };
    });

    const payload = {
      question: state.lastQuestion,
      edge_view: el("edge-view-select").value || "native",
      system: el("system-select").value || "auto",
      selected_node_id: opts.selected_node_id || null,
      session_target: (() => {
        const last = state.askTurns[state.askTurns.length - 1]?.response;
        if (!last || ["OVERVIEW", "HOTSPOTS"].includes(last.intent)) return null;
        const symbol = last.selected_symbol || last.session_symbol;
        return typeof symbol === "string" ? symbol : symbol?.qualified_name || symbol?.name || null;
      })(),
      search_instead: Boolean(opts.search_instead),
      top_k: 10,
      history: historyCtx,
    };
    const data = await apiFetch(
      `/api/v1/projects/${encodeURIComponent(state.projectId)}/ask`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );
    state.lastAskData = data;
    state.askTurns.push({
      question: state.lastQuestion,
      timestamp: new Date().toLocaleTimeString(),
      response: data,
    });
    renderAskThread();
    renderAskResponse(data);
    if (state.historyEnabled) refreshHistoryChips();
  }

  async function runOllamaSynthesis() {
    const q = (el("ask-input").value || state.lastQuestion || "").trim();
    if (!state.projectId || !q) return;
    const box = el("ask-ollama-box");
    clearEl(box);
    box.classList.remove("hidden");
    const hdr = make("div", { cls: "card-head" });
    const badge = make("span", { cls: "pill pill-llm", text: `Local LLM (${state.ollamaModel || "Ollama"}) · Streaming…` });
    const statsSpan = make("span", { cls: "small-note" });
    hdr.append(badge, statsSpan);
    const streamBody = make("div", { cls: "md-doc-body" });
    box.append(hdr, streamBody);

    let fullText = "";
    try {
      const resp = await fetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/ask/synthesize`, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-RepoLens-CSRF": CSRF_TOKEN },
        body: JSON.stringify({
          question: q,
          edge_view: el("edge-view-select").value || "native",
          system: el("system-select").value || "auto",
          stream: true,
          history: state.askTurns.slice(-3).map((t) => ({ question: t.question, summary: t.response?.answer_summary || "" })),
        }),
      });
      if (!resp.ok) {
        const errJ = await resp.json().catch(() => ({}));
        throw new Error(errJ.detail || `Synthesis failed (${resp.status})`);
      }
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (const ln of lines) {
          if (!ln.trim()) continue;
          const pkt = JSON.parse(ln);
          if (pkt.type === "deterministic" && pkt.data) {
            renderAskResponse(pkt.data);
            box.classList.remove("hidden");
          } else if (pkt.type === "token") {
            fullText += pkt.token || "";
            streamBody.textContent = fullText;
            if (pkt.done) {
              badge.textContent = `Local LLM Draft (${state.ollamaModel || "Ollama"})`;
              statsSpan.textContent = pkt.tokens_per_sec ? `${pkt.eval_count} tok · ${pkt.tokens_per_sec} tok/s` : "";
            }
          } else if (pkt.type === "error") {
            throw new Error(pkt.detail || "Stream error");
          }
        }
      }
      if (fullText) renderMarkdownToElement(streamBody, fullText, { onOpenSource: openSource });
    } catch (err) {
      streamBody.textContent = err.message;
    }
  }

  function renderAskResponse(data) {
    el("ask-empty-state").classList.add("hidden");
    el("ask-answer-area").classList.remove("hidden");
    el("ask-ollama-box")?.classList.add("hidden");

    if (
      data.selected_symbol
      && (data.selected_symbol.qualified_name || data.selected_symbol.name)
      && ["DEFINE", "EXPLAIN", "FLOW", "CALLERS", "CALLEES", "TESTS"].includes(data.intent)
    ) {
      state.sessionTarget = data.selected_symbol.qualified_name || data.selected_symbol.name;
    } else if (["OVERVIEW", "HOTSPOTS"].includes(data.intent) || !(data.results || []).length) {
      state.sessionTarget = null;
    }

    const followPrefix = data.followup_note ? `${data.followup_note} · ` : "";
    el("ask-interpretation").textContent = `${followPrefix}${data.how_i_read_it || ""} (${data.wall_ms || 0} ms)`;
    el("btn-search-instead").classList.toggle("hidden", !data.can_search_instead);

    const disBox = el("ask-disambiguation");
    clearEl(disBox);
    if (data.disambiguation && (data.disambiguation.candidates || []).length) {
      disBox.classList.remove("hidden");
      appendFormattedInline(disBox, data.disambiguation.prompt + " ", openSource);
      const row = make("div", { cls: "btn-row" });
      for (const c of data.disambiguation.candidates) {
        const b = make("button", {
          cls: "chip-btn",
          type: "button",
          text: `${c.qualified_name} (${c.file}:${c.start_line})`,
        });
        b.addEventListener("click", () => {
          state.sessionTarget = c.node_id;
          runAsk(state.lastQuestion, { selected_node_id: c.node_id });
        });
        row.appendChild(b);
      }
      disBox.appendChild(row);
    } else {
      disBox.classList.add("hidden");
    }

    const sumBox = el("ask-summary");
    clearEl(sumBox);
    if (data.answer_summary) {
      const directEl = make("div", { cls: "ask-direct-answer" });
      appendFormattedInline(directEl, data.answer_summary, openSource);
      sumBox.appendChild(directEl);
    }
    if (Array.isArray(data.structured_fields) && data.structured_fields.length) {
      for (const f of data.structured_fields) {
        const block = make("div", { cls: "sec-block" });
        block.appendChild(make("span", { cls: "sec-label", text: f.label }));
        const valWrap = make("div", { cls: "sec-text" });
        if (f.file) {
          if (f.value && f.value.startsWith(f.file + ":")) {
            valWrap.appendChild(makeFileRefBtn(f.file, null, null, f.file));
            valWrap.appendChild(makeFileRefBtn(f.file, f.line || 1, f.line || 1, f.value.slice(f.file.length)));
          } else if (f.value === f.file || !f.line) {
            valWrap.appendChild(makeFileRefBtn(f.file, null, null, f.value || f.file));
          } else {
            appendFormattedInline(valWrap, f.value, openSource);
          }
        } else {
          appendFormattedInline(valWrap, f.value, openSource);
        }
        block.appendChild(valWrap);
        sumBox.appendChild(block);
      }
      if (
        Array.isArray(data.results)
        && data.results.length > 1
        && !["HOTSPOTS", "TESTS", "CALLERS", "CALLEES"].includes(data.intent)
        && !(data.sections && data.sections.relationships)
      ) {
        const relBlock = make("div", { cls: "sec-block" });
        relBlock.appendChild(make("span", { cls: "sec-label", text: "Other Matches" }));
        const relWrap = make("div", { cls: "btn-row" });
        for (const r of data.results.slice(1, 5)) {
          const lbl = `${r.qualified_name} (${r.file}:${r.start_line})`;
          const btn = make("button", { cls: "chip-btn", type: "button", text: lbl });
          btn.addEventListener("click", () =>
            openSource(
              r.file,
              Math.max(1, (r.start_line || 1) - 5),
              (r.end_line || r.start_line || 1) + 15,
              r.start_line || 1,
              r.end_line || r.start_line || 1
            )
          );
          relWrap.appendChild(btn);
        }
        relBlock.appendChild(relWrap);
        sumBox.appendChild(relBlock);
      }
    }

    const stmtsUl = el("ask-statements");
    clearEl(stmtsUl);
    for (const st of data.answer_statements || []) {
      const li = make("li");
      const fb = friendlyBadge(st.label);
      li.appendChild(make("span", { cls: fb.cls, text: st.plain_label || fb.text, title: st.tooltip || fb.title }));
      li.appendChild(document.createTextNode(" "));
      appendFormattedInline(li, st.text, openSource);
      if (st.source_ref && st.source_ref.file) {
        li.appendChild(document.createTextNode(" "));
        const refBtn = make("button", {
          cls: "btn-link",
          type: "button",
          text: `${st.source_ref.file}:${st.source_ref.start_line}`,
        });
        refBtn.addEventListener("click", () =>
          openSource(
            st.source_ref.file,
            Math.max(1, st.source_ref.start_line - 5),
            (st.source_ref.end_line || st.source_ref.start_line) + 15,
            st.source_ref.start_line,
            st.source_ref.end_line
          )
        );
        li.appendChild(refBtn);
      }
      stmtsUl.appendChild(li);
    }

    const secBox = el("ask-sections");
    clearEl(secBox);
    const sec = data.sections || {};
    if (sec.readme && (sec.readme.lines || []).length) {
      secBox.appendChild(make("div", { cls: "small-note", text: `Verbatim from ${sec.readme.file}:` }));
      secBox.appendChild(make("pre", { cls: "code-pre", text: sec.readme.lines.join("\n") }));
    }
    if (sec.overview_architecture && (sec.overview_architecture.packages || []).length) {
      const ovSec = make("div", { cls: "ask-section-card" });
      ovSec.appendChild(make("div", { cls: "ask-section-title", text: "Core Packages & Architecture" }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const pk of sec.overview_architecture.packages.slice(0, 8)) {
        const li = make("li");
        li.appendChild(make("code", { text: pk.package }));
        li.appendChild(document.createTextNode(` — ${pk.files} files, ${pk.functions} functions` + (pk.summary ? ` · ${pk.summary}` : "")));
        ul.appendChild(li);
      }
      ovSec.appendChild(ul);
      secBox.appendChild(ovSec);
    }
    if (Array.isArray(sec.items) && sec.items.length && sec.hotspot_kind) {
      renderHotspotTable(secBox, sec.hotspot_kind, sec.items);
    }
    if (Array.isArray(sec.test_explanations) && sec.test_explanations.length) {
      renderTestExplanations(secBox, sec.test_explanations);
    }
    if (sec.explanation && (sec.explanation.algorithm || sec.explanation.rationale || sec.explanation.caller_usage)) {
      renderAlgorithmSection(secBox, sec.explanation);
    } else if (sec.explanation && Array.isArray(sec.explanation.processing_steps) && sec.explanation.processing_steps.length) {
      renderExplanationSteps(secBox, sec.explanation);
    }
    if (sec.execution_flow) {
      renderExecutionFlowStrip(secBox, sec.execution_flow);
    }
    if (sec.relationships && (sec.relationships.related_workflow_functions || []).length) {
      renderRelatedWorkflowSection(secBox, sec.relationships.related_workflow_functions);
    }
    if (sec.call_groups && sec.direction === "outgoing") {
      renderGroupedCallees(secBox, sec.call_groups);
    }
    if (sec.resolved_items || sec.possible_items) {
      renderEdgeGroupSection(secBox, sec.direction === "incoming" ? "Direct callers (with call sites)" : "Resolved links", sec.resolved_items || []);
      if (Array.isArray(sec.indirect_items) && sec.indirect_items.length) {
        renderIndirectCallersSection(secBox, sec.indirect_items);
      }
      if ((sec.possible_items || []).length) {
        renderEdgeGroupSection(secBox, "Possible links (ambiguous)", sec.possible_items);
      }
    }
    if (sec.outgoing_internal || sec.incoming_importers) {
      renderEdgeGroupSection(secBox, "Resolved internal imports", sec.outgoing_internal || []);
      renderEdgeGroupSection(secBox, "Reverse importers", sec.incoming_importers || []);
    }

    const cavUl = el("ask-caveats");
    clearEl(cavUl);
    for (const c of data.caveats || []) {
      const li = make("li");
      appendFormattedInline(li, c, openSource);
      cavUl.appendChild(li);
    }
    el("ask-disclaimer").textContent = data.disclaimer || "";

    const fuRow = el("ask-followups");
    clearEl(fuRow);
    for (const q of data.follow_up_chips || []) {
      const btn = make("button", { cls: "chip-btn", type: "button", text: q });
      btn.addEventListener("click", () => {
        el("ask-input").value = q;
        runAsk(q);
      });
      fuRow.appendChild(btn);
    }

    const results = data.results || [];
    const hitSpan = el("ask-hit-count");
    if (hitSpan) hitSpan.textContent = String(results.length);
    const toggleBtn = el("btn-toggle-evidence");
    const resList = el("ask-results-list");
    clearEl(resList);
    resList.classList.add("hidden");
    if (toggleBtn) {
      toggleBtn.textContent = `Show Evidences (${results.length})`;
      toggleBtn.disabled = results.length === 0;
    }
    for (const r of results) {
      resList.appendChild(renderResultCard(r));
    }
    if (results.length && results[0].file) {
      openSource(
        results[0].file,
        Math.max(1, (results[0].start_line || 1) - 4),
        (results[0].end_line || 1) + 12,
        results[0].start_line,
        results[0].end_line,
        true
      );
      if (results[0].node_id) state.lastResultNodeId = results[0].node_id;
    }
  }

  function renderHotspotTable(parent, kind, items) {
    const wrap = make("div", { cls: "ask-section-card" });
    const title = kind === "complex" ? "Ranked Complexity Breakdown" : `Ranked Results (${kind})`;
    wrap.appendChild(make("div", { cls: "ask-section-title", text: title }));
    const tblWrap = make("div", { cls: "ask-table-wrap" });
    const tbl = make("table", { cls: "data-table" });
    const thead = make("thead");
    const htr = make("tr");
    const cols = kind === "complex"
      ? ["#", "Function", "Location", "CCN", "Nesting", "LOC", "Why Complex"]
      : ["#", "Function", "Location", "Metric", "CCN", "LOC"];
    for (const c of cols) htr.appendChild(make("th", { text: c }));
    thead.appendChild(htr);
    tbl.appendChild(thead);

    const tbody = make("tbody");
    for (const it of items.slice(0, 10)) {
      const tr = make("tr");
      tr.appendChild(make("td", { text: String(it.rank || "") }));
      const fnTd = make("td");
      const btn = make("button", { cls: "btn-link", type: "button", text: it.name || it.qualified_name || "" });
      btn.addEventListener("click", () =>
        openSource(it.file, Math.max(1, (it.start_line || 1) - 4), (it.end_line || it.start_line || 1) + 12, it.start_line || 1, it.end_line || it.start_line || 1)
      );
      fnTd.appendChild(btn);
      tr.appendChild(fnTd);
      const locTd = make("td");
      if (it.file) {
        locTd.appendChild(makeFileRefBtn(it.file, null, null, it.file));
        locTd.appendChild(makeFileRefBtn(it.file, it.start_line || 1, it.end_line || it.start_line || 1, `:${it.start_line || 1}-${it.end_line || it.start_line || 1}`));
      }
      tr.appendChild(locTd);
      if (kind === "complex") {
        tr.appendChild(make("td", { text: String(it.cyclomatic ?? "—") }));
        tr.appendChild(make("td", { text: String(it.max_nesting ?? "—") }));
        tr.appendChild(make("td", { text: String(it.loc ?? "—") }));
        tr.appendChild(make("td", { text: it.why_complex || "See AST branches" }));
      } else {
        const mVal = kind === "called" ? `${it.resolved_callers ?? 0} callers` : (kind === "largest" ? `${it.loc ?? 0} LOC` : String(it.note || kind));
        tr.appendChild(make("td", { text: mVal }));
        tr.appendChild(make("td", { text: String(it.cyclomatic ?? "—") }));
        tr.appendChild(make("td", { text: String(it.loc ?? "—") }));
      }
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    tblWrap.appendChild(tbl);
    wrap.appendChild(tblWrap);
    parent.appendChild(wrap);
  }

  function renderTestExplanations(parent, tests) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: `Inspected Tests (${tests.length})` }));
    const ul = make("ul", { cls: "stmt-list" });
    for (const t of tests) {
      const li = make("li");
      const btn = make("button", { cls: "btn-link", type: "button", text: t.name });
      btn.addEventListener("click", () =>
        openSource(t.file, Math.max(1, (t.start_line || 1) - 3), (t.end_line || t.start_line || 1) + 10, t.start_line || 1, t.end_line || t.start_line || 1)
      );
      li.appendChild(btn);
      if (t.file) {
        li.appendChild(document.createTextNode(" ("));
        li.appendChild(makeFileRefBtn(t.file, null, null, t.file));
        li.appendChild(makeFileRefBtn(t.file, t.start_line || 1, t.end_line || t.start_line || 1, `:${t.start_line || 1}`));
        li.appendChild(document.createTextNode(")"));
      }
      li.appendChild(document.createTextNode(" — "));
      appendFormattedInline(li, t.explanation || "", openSource);
      ul.appendChild(li);
    }
    wrap.appendChild(ul);
    parent.appendChild(wrap);
  }

  function renderAlgorithmSection(parent, exp) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: "Algorithm & Design Rationale" }));
    const addRow = (lbl, txt) => {
      if (!txt) return;
      const b = make("div", { cls: "sec-block" });
      b.appendChild(make("span", { cls: "sec-label", text: lbl }));
      const v = make("div", { cls: "sec-text" });
      appendFormattedInline(v, txt, openSource);
      b.appendChild(v);
      wrap.appendChild(b);
    };
    addRow("How It Works", exp.algorithm || "");
    addRow("Why This Design", exp.rationale || "");
    addRow("Used For", exp.caller_usage || "");
    parent.appendChild(wrap);
  }

  function renderRelatedWorkflowSection(parent, items) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: "Related Search Matches (Lexical / Workflow — Not Direct Calls)" }));
    const row = make("div", { cls: "btn-row" });
    for (const r of items.slice(0, 5)) {
      const b = make("button", { cls: "chip-btn", type: "button", text: `${r.qualified_name || r.name} (${r.file}:${r.start_line})` });
      b.addEventListener("click", () =>
        openSource(r.file, Math.max(1, (r.start_line || 1) - 4), (r.start_line || 1) + 16, r.start_line || 1, r.start_line || 1)
      );
      row.appendChild(b);
    }
    wrap.appendChild(row);
    parent.appendChild(wrap);
  }

  function renderExplanationSteps(parent, exp) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: "Implementation Flow (AST)" }));
    const ol = make("ol", { cls: "stmt-list" });
    for (const s of exp.processing_steps || []) {
      const li = make("li");
      appendFormattedInline(li, s, openSource);
      ol.appendChild(li);
    }
    wrap.appendChild(ol);
    parent.appendChild(wrap);
  }

  function renderExecutionFlowStrip(parent, flow) {
    const upstream = flow.upstream_chain || [];
    const callers = flow.direct_callers || [];
    const callees = flow.direct_callees || [];
    const nextHops = flow.second_hop_callees || [];
    if (!upstream.length && !callers.length && !callees.length) return;
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: "Resolved Execution Flow" }));
    const strip = make("div", { cls: "ask-flow-strip" });

    const addStage = (title, nodes, isTarget) => {
      if (!nodes.length) return;
      if (strip.children.length > 0) strip.appendChild(make("span", { cls: "ask-flow-arrow", text: "→" }));
      const box = make("div", { cls: isTarget ? "ask-flow-stage ask-flow-stage-target" : "ask-flow-stage" });
      box.appendChild(make("div", { cls: "ask-flow-stage-lbl", text: title }));
      const row = make("div", { cls: "btn-row" });
      for (const n of nodes.slice(0, 4)) {
        const b = make("button", { cls: "chip-btn", type: "button", text: n.name });
        b.title = `${n.qualified_name} (${n.file}:${n.start_line})`;
        b.addEventListener("click", () =>
          openSource(n.file, Math.max(1, (n.start_line || 1) - 4), (n.end_line || n.start_line || 1) + 12, n.start_line || 1, n.end_line || n.start_line || 1)
        );
        row.appendChild(b);
      }
      box.appendChild(row);
      strip.appendChild(box);
    };

    if (upstream.length > 1) {
      addStage("Upstream Entry", [upstream[0]], false);
      for (let i = 1; i < upstream.length; i++) {
        addStage(i === upstream.length - 1 ? "Direct Caller" : "Intermediate", [upstream[i]], false);
      }
      const extras = callers.filter((c) => !upstream.some((u) => u.node_id === c.node_id));
      if (extras.length) addStage("Other Direct Callers", extras, false);
    } else {
      addStage("Direct Callers", callers, false);
    }
    if (flow.target) addStage("Current Symbol", [flow.target], true);
    addStage("Calls Into", callees, false);
    addStage("Downstream (2-hop)", nextHops, false);

    wrap.appendChild(strip);
    if (!callees.length) {
      wrap.appendChild(make("div", { cls: "small-note", text: "Static call chain ends here (leaf helper; returns directly to caller without project sub-calls)." }));
    } else if (!upstream.length && !callers.length) {
      wrap.appendChild(make("div", { cls: "small-note", text: "No resolved upstream callers found beyond this function in the static graph." }));
    }
    parent.appendChild(wrap);
  }

  function renderGroupedCallees(parent, cg) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: "Categorized Dependencies & Calls" }));
    const addGroup = (label, items, formatter) => {
      const block = make("div", { cls: "sec-block" });
      block.appendChild(make("span", { cls: "sec-label", text: label }));
      const valWrap = make("div", { cls: "sec-text" });
      if (!items.length) {
        valWrap.textContent = "None detected";
      } else {
        formatter(valWrap, items);
      }
      block.appendChild(valWrap);
      wrap.appendChild(block);
    };
    addGroup("Project Functions", cg.project_calls || [], (elWrap, items) => {
      const row = make("div", { cls: "btn-row" });
      for (const c of items.slice(0, 8)) {
        const b = make("button", { cls: "chip-btn", type: "button", text: `${c.name} (${c.file}:${c.start_line})` });
        b.addEventListener("click", () => openSource(c.file, Math.max(1, (c.start_line || 1) - 4), (c.start_line || 1) + 15, c.start_line, c.start_line));
        row.appendChild(b);
      }
      elWrap.appendChild(row);
    });
    addGroup("External / Library", cg.external_calls || [], (elWrap, items) => {
      appendFormattedInline(elWrap, items.slice(0, 10).map((x) => `\`${x}\``).join(", "), openSource);
    });
    addGroup("Built-in / Ops", (cg.builtin_calls || []).concat(cg.method_or_other_calls || []), (elWrap, items) => {
      appendFormattedInline(elWrap, items.slice(0, 12).map((x) => `\`${x}\``).join(", "), openSource);
    });
    if ((cg.unresolved_calls || []).length) {
      addGroup("Unresolved / Dynamic", cg.unresolved_calls || [], (elWrap, items) => {
        appendFormattedInline(elWrap, items.slice(0, 8).map((u) => `\`${u.target}\``).join(", "), openSource);
      });
    }
    parent.appendChild(wrap);
  }

  function renderIndirectCallersSection(parent, indirectItems) {
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: `Indirect 2-Hop Callers (${indirectItems.length})` }));
    const ul = make("ul", { cls: "stmt-list" });
    for (const ic of indirectItems.slice(0, 8)) {
      const li = make("li");
      li.appendChild(make("code", { text: ic.qualified_name || ic.name }));
      li.appendChild(document.createTextNode(` (calls via `));
      li.appendChild(make("code", { text: ic.via || "" }));
      li.appendChild(document.createTextNode(") "));
      if (ic.file) {
        li.appendChild(makeFileRefBtn(ic.file, null, null, ic.file));
        li.appendChild(makeFileRefBtn(ic.file, ic.start_line || 1, ic.start_line || 1, `:${ic.start_line || 1}`));
      }
      ul.appendChild(li);
    }
    wrap.appendChild(ul);
    parent.appendChild(wrap);
  }

  function renderEdgeGroupSection(parent, heading, items) {
    if (!items || !items.length) return;
    const wrap = make("div", { cls: "ask-section-card" });
    wrap.appendChild(make("div", { cls: "ask-section-title", text: `${heading} (${items.length})` }));
    const ul = make("ul", { cls: "stmt-list" });
    for (const it of items.slice(0, 12)) {
      const li = make("li");
      li.appendChild(
        make("span", {
          text: `${it.src_label} -> ${it.dst_label} (${String(it.kind || "").toLowerCase()} · ${String(it.status || "").toLowerCase()}) `,
        })
      );
      if (it.call_site_file) {
        li.appendChild(makeFileRefBtn(it.call_site_file, null, null, it.call_site_file));
        li.appendChild(makeFileRefBtn(it.call_site_file, it.call_site_line || 1, it.call_site_line || 1, `:${it.call_site_line || 1}`));
      }
      if (it.call_site_snippet) {
        li.appendChild(document.createElement("br"));
        li.appendChild(make("code", { cls: "ask-snippet-code", text: it.call_site_snippet }));
      }
      ul.appendChild(li);
    }
    wrap.appendChild(ul);
    parent.appendChild(wrap);
  }

  function renderResultCard(r) {
    const card = make("article", { cls: "learn-card" });
    const head = make("div", { cls: "card-head" });
    const left = make("div");
    const titleBtn = make("button", { cls: "btn-link", type: "button", text: `#${r.rank} ${r.qualified_name}` });
    titleBtn.addEventListener("click", () => {
      state.lastResultNodeId = r.node_id;
      openSource(r.file, Math.max(1, (r.start_line || 1) - 4), (r.end_line || 1) + 12, r.start_line, r.end_line);
    });
    left.appendChild(titleBtn);
    if (r.file) {
      left.appendChild(document.createTextNode("  "));
      left.appendChild(makeFileRefBtn(r.file, null, null, r.file));
      left.appendChild(makeFileRefBtn(r.file, r.start_line || 1, r.end_line || r.start_line || 1, `:${r.start_line || 1}-${r.end_line || r.start_line || 1}`));
    }
    head.appendChild(left);

    const badges = make("div", { cls: "btn-row" });
    badges.appendChild(make("span", { cls: "pill pill-muted", text: r.language }));
    if (r.content_verified) badges.appendChild(make("span", { cls: "pill pill-safe", text: "Verified" }));
    head.appendChild(badges);
    card.appendChild(head);

    if (r.signature) {
      card.appendChild(make("div", { cls: "small-note", text: `Implemented here (${r.kind || "symbol"}): ${r.signature}` }));
    }
    if (r.body_excerpt) card.appendChild(make("pre", { cls: "code-pre", text: r.body_excerpt }));

    const ev = r.evidence;
    if (ev) {
      const det = make("details", { cls: "sub-box" });
      det.appendChild(make("summary", { text: "Evidence bundle (paths & matched terms)" }));
      if ((ev.selected_path || []).length) {
        const plist = make("ul", { cls: "stmt-list" });
        for (const step of ev.selected_path) {
          const li = make("li");
          li.appendChild(document.createTextNode(`${step.src_label} -> ${step.dst_label} (${step.kind}, ${step.status}, conf=${step.confidence}) @ `));
          if (step.call_site_file) {
            li.appendChild(makeFileRefBtn(step.call_site_file, null, null, step.call_site_file));
            li.appendChild(makeFileRefBtn(step.call_site_file, step.call_site_line || 1, step.call_site_line || 1, `:${step.call_site_line || 1}`));
          }
          plist.appendChild(li);
        }
        det.appendChild(plist);
      }
      if (ev.lexical_match && (ev.lexical_match.matched_tokens_all || []).length) {
        det.appendChild(make("div", { cls: "small-note", text: `Matched tokens: ${ev.lexical_match.matched_tokens_all.join(", ")}` }));
      }
      card.appendChild(det);
    }
    return card;
  }

  // -------------------------------------------------------------------------
  // Overview, Neighbourhood Graph, Cards & Source Inspector
  // -------------------------------------------------------------------------
  function renderOverviewCard(card) {
    const wrap = el("overview-body");
    clearEl(wrap);
    if (!card) return;
    wrap.appendChild(make("h2", { text: card.root_name }));
    wrap.appendChild(make("p", { cls: "section-sub", text: "Repository overview · Start with an entry point or ask a question." }));
    const ask = make("button", { cls: "btn-primary", type: "button", text: "Ask about this repository" });
    ask.addEventListener("click", () => switchWorkspaceTab("ask"));
    wrap.appendChild(ask);

    const statGrid = make("div", { cls: "overview-cards" });
    const langs = Object.keys(card.languages || {}).length;
    const stats = [
      ["Indexed Files", card.files_total ?? (card.file_count || 0)],
      ["Languages", langs],
      ["Entry Points", (card.entry_point_candidates || []).length],
      ["Key Hubs (PPR)", (card.top_hubs || []).length],
    ];
    for (const [lbl, val] of stats) {
      const tile = make("div", { cls: "stat-card" });
      tile.appendChild(make("div", { cls: "stat-val", text: String(val) }));
      tile.appendChild(make("div", { cls: "stat-lbl", text: lbl }));
      statGrid.appendChild(tile);
    }
    wrap.appendChild(statGrid);

    const factsCard = make("div", { cls: "learn-card" });
    factsCard.appendChild(make("h4", { text: "Deterministic Snapshot Summary" }));
    for (const f of card.facts || []) {
      const p = make("p");
      const fb = friendlyBadge(f.label);
      p.appendChild(make("span", { cls: fb.cls, text: fb.text, title: fb.title }));
      p.appendChild(document.createTextNode(" "));
      appendFormattedInline(p, f.text, openSource);
      factsCard.appendChild(p);
    }
    wrap.appendChild(factsCard);

    if ((card.entry_point_candidates || []).length) {
      const epCard = make("div", { cls: "learn-card" });
      epCard.appendChild(make("h4", { text: "Entry Points" }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const ep of card.entry_point_candidates.slice(0, 15)) {
        const li = make("li");
        const b = make("button", { cls: "btn-link", type: "button", text: `${ep.qualified_name} (${ep.file}:${ep.line})` });
        b.addEventListener("click", () => openSource(ep.file, Math.max(1, ep.line - 5), ep.line + 25, ep.line, ep.line));
        li.appendChild(b);
        ul.appendChild(li);
      }
      epCard.appendChild(ul);
      wrap.appendChild(epCard);
    }

    if (!(card.entry_point_candidates || []).length) {
      const hint = make("p", { cls: "small-note", text: "No entry points were detected. Browse files in Explorer or select an architectural hub to start exploring." });
      wrap.appendChild(hint);
    }

    if ((card.top_hubs || []).length) {
      const hCard = make("div", { cls: "learn-card" });
      hCard.appendChild(make("h4", { text: "Architectural Hubs (Function PageRank)" }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const h of card.top_hubs.slice(0, 15)) {
        const li = make("li");
        const b = make("button", { cls: "btn-link", type: "button", text: h.qualified_name });
        b.addEventListener("click", () => openSource(h.file, null, null));
        li.appendChild(b);
        if (h.file) {
          li.appendChild(document.createTextNode(" ("));
          li.appendChild(makeFileRefBtn(h.file, null, null, h.file));
          li.appendChild(document.createTextNode(")"));
        }
        li.appendChild(make("span", { cls: "small-note", text: ` · PR=${h.pagerank}, CCN=${h.cyclomatic ?? "n/a"}` }));
        ul.appendChild(li);
      }
      hCard.appendChild(ul);
      wrap.appendChild(hCard);
    }
  }

  function findSymbolNodeIdByQuery(query) {
    const q = (query || "").trim().toLowerCase();
    if (!q || !state.treeData || !Array.isArray(state.treeData.files)) return null;
    for (const f of state.treeData.files) {
      for (const s of f.symbols || []) {
        if ((s.name || "").toLowerCase() === q || (s.qualified_name || "").toLowerCase() === q) return s.id;
      }
    }
    for (const f of state.treeData.files) {
      for (const s of f.symbols || []) {
        if ((s.name || "").toLowerCase().includes(q) || (s.qualified_name || "").toLowerCase().includes(q)) return s.id;
      }
      if (f.path.toLowerCase().includes(q) && (f.symbols || []).length) return f.symbols[0].id;
    }
    return null;
  }

  async function loadNeighbourhood(nodeId) {
    if (!state.projectId) return;
    let targetId = nodeId || state.lastResultNodeId || state.sessionTarget;
    if (!targetId && state.treeData && Array.isArray(state.treeData.files)) {
      for (const f of state.treeData.files) {
        if (!NOISE_RE.test(f.path) && f.symbols && f.symbols.length) {
          targetId = f.symbols[0].id;
          break;
        }
      }
    }
    if (!targetId) return;
    state.lastResultNodeId = targetId;
    const kindVal = el("nb-kind")?.value || "";
    const depthVal = el("nb-depth")?.value || "1";
    const maxNodes = depthVal === "3" ? 96 : depthVal === "2" ? 64 : 48;
    const data = await apiFetch(
      `/api/v1/projects/${encodeURIComponent(state.projectId)}/neighbourhood?node_id=${encodeURIComponent(targetId)}&depth=${encodeURIComponent(depthVal)}&max_nodes=${maxNodes}&statuses=${encodeURIComponent(el("nb-status").value)}&kinds=${encodeURIComponent(kindVal)}&edge_view=${encodeURIComponent(el("edge-view-select").value)}`
    );
    if (window.RepoLensGraph) {
      window.RepoLensGraph.renderNeighbourhoodGraph(
        el("graph-canvas"),
        el("graph-edges-table"),
        data,
        (nd) => {
          state.lastResultNodeId = nd.id;
          loadNeighbourhood(nd.id);
          if (nd.file) openSource(nd.file, Math.max(1, (nd.start_line || 1) - 5), (nd.start_line || 1) + 25, nd.start_line, nd.start_line);
        }
      );
    }
  }

  async function loadCardView() {
    if (!state.projectId) return;
    const out = el("card-output");
    clearEl(out);
    try {
      const resp = await apiFetch(
        `/api/v1/projects/${encodeURIComponent(state.projectId)}/card?level=${encodeURIComponent(el("card-level").value)}&target=${encodeURIComponent(el("card-target").value.trim() || ".")}&edge_view=${encodeURIComponent(el("edge-view-select").value)}`
      );
      const card = resp.card || {};
      state.lastCardMarkdown = resp.markdown || "";
      const c = make("div", { cls: "learn-card" });
      c.appendChild(make("h3", { text: `${String(card.level || "").toUpperCase()} Card` }));
      for (const fct of card.facts || []) {
        const p = make("p");
        const fb = friendlyBadge(fct.label);
        p.appendChild(make("span", { cls: fb.cls, text: fb.text, title: fb.title }));
        p.appendChild(document.createTextNode(" "));
        appendFormattedInline(p, fct.text, openSource);
        c.appendChild(p);
      }
      const mdBox = make("div", { cls: "md-doc-body" });
      renderMarkdownToElement(mdBox, resp.markdown || "", { onOpenSource: openSource });
      c.appendChild(mdBox);
      out.appendChild(c);
    } catch (err) {
      out.appendChild(make("div", { cls: "inline-error", text: err.message }));
    }
  }

  function updateSourceButtons() {
    const hasFile = Boolean(state.currentSource && state.currentSource.file);
    if (el("btn-src-ask")) el("btn-src-ask").disabled = !hasFile;
    if (el("btn-src-lesson")) el("btn-src-lesson").disabled = !hasFile;
    for (const id of ["btn-src-copy", "btn-src-explain", "btn-src-doc", "btn-src-impact"]) {
      const btn = el(id);
      if (btn) btn.disabled = !hasFile;
    }
  }

  const SRC_KW_RE = /\b(async|await|break|case|catch|class|const|continue|def|default|del|do|elif|else|enum|except|export|extends|false|False|finally|for|from|func|function|if|implements|import|in|interface|is|let|match|None|null|package|pass|private|public|raise|return|self|static|struct|switch|throw|true|True|try|type|typeof|undefined|var|void|while|with|yield)\b/;

  function appendHighlightedCode(td, lineText, language) {
    const raw = String(lineText || "");
    if (!raw || raw.length > 500) {
      td.textContent = raw;
      return;
    }
    const langLow = String(language || "").toLowerCase();
    const isCodeLang = ["python", "javascript", "typescript", "tsx", "java", "go", "c", "cpp", "rust", "css", "json", "yaml", "toml", "sql"].includes(langLow);
    if (!isCodeLang) {
      td.textContent = raw;
      return;
    }
    const tokRe = /(#.*$|\/\/.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`[^`]*`|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)/g;
    let last = 0;
    let m;
    while ((m = tokRe.exec(raw)) !== null) {
      if (m.index > last) {
        td.appendChild(document.createTextNode(raw.slice(last, m.index)));
      }
      const tok = m[0];
      let cls = null;
      if ((tok.startsWith("#") && (langLow === "python" || langLow === "yaml" || langLow === "toml")) || tok.startsWith("//")) {
        cls = "src-cmt";
      } else if (tok.startsWith('"') || tok.startsWith("'") || tok.startsWith("`")) {
        cls = "src-str";
      } else if (/^\d/.test(tok)) {
        cls = "src-num";
      } else if (SRC_KW_RE.test(tok)) {
        cls = "src-kw";
      }
      if (cls) {
        td.appendChild(make("span", { cls, text: tok }));
      } else {
        td.appendChild(document.createTextNode(tok));
      }
      last = m.index + tok.length;
    }
    if (last < raw.length) {
      td.appendChild(document.createTextNode(raw.slice(last)));
    }
  }

  function renderSourceLines(lines, hlStart, hlEnd, queryTxt, language) {
    const viewer = el("source-viewer");
    clearEl(viewer);
    const token = ++state.sourceRenderToken;
    const tbl = make("table", { cls: "src-table" });
    const tbody = make("tbody");
    const lang = language || (state.currentSource && state.currentSource.language) || "";
    const q = (queryTxt || "").trim().toLowerCase();
    let matchCount = 0;
    const allLines = lines || [];

    const buildRow = (item) => {
      const textMatch = q && String(item.text || "").toLowerCase().includes(q);
      if (textMatch) matchCount += 1;
      const isHl = hlStart && item.line >= hlStart && item.line <= (hlEnd || hlStart);
      let cls = "src-row";
      if (isHl) cls += " hl";
      if (textMatch) cls += " find-hit";

      const tr = make("tr", { cls });
      const lnTd = make("td", { cls: "src-ln", text: String(item.line), title: "Inspect line card" });
      lnTd.addEventListener("click", () => {
        if (state.currentSource.file) {
          el("card-level").value = "line";
          el("card-target").value = `${state.currentSource.file}:${item.line}`;
          switchWorkspaceTab("cards");
        }
      });
      const codeTd = make("td", { cls: "src-code" });
      appendHighlightedCode(codeTd, item.text, lang);
      tr.append(lnTd, codeTd);
      return tr;
    };

    const firstChunkEnd = Math.min(allLines.length, 450);
    for (let i = 0; i < firstChunkEnd; i++) {
      tbody.appendChild(buildRow(allLines[i]));
    }
    tbl.appendChild(tbody);
    viewer.appendChild(tbl);

    const cntEl = el("source-find-count");
    if (cntEl) cntEl.textContent = q ? `${matchCount} match(es)` : "";

    if (!hlStart) {
      viewer.scrollTop = 0;
    } else {
      const hlRow = tbody.querySelector(".src-row.hl");
      if (hlRow && typeof hlRow.scrollIntoView === "function") {
        hlRow.scrollIntoView({ block: "center" });
      }
    }

    if (firstChunkEnd < allLines.length) {
      let cursor = firstChunkEnd;
      const appendNextBatch = () => {
        if (state.sourceRenderToken !== token) return;
        const frag = document.createDocumentFragment();
        const batchEnd = Math.min(allLines.length, cursor + 400);
        for (; cursor < batchEnd; cursor++) {
          frag.appendChild(buildRow(allLines[cursor]));
        }
        tbody.appendChild(frag);
        if (cntEl && q) cntEl.textContent = `${matchCount} match(es)`;
        if (hlStart && cursor >= hlStart) {
          const hlRow = tbody.querySelector(".src-row.hl");
          if (hlRow && typeof hlRow.scrollIntoView === "function") {
            hlRow.scrollIntoView({ block: "center" });
          }
        }
        if (cursor < allLines.length) {
          window.requestAnimationFrame(appendNextBatch);
        }
      };
      window.requestAnimationFrame(appendNextBatch);
    }
  }

  let sourceRequest = 0;
  async function openSource(file, startLine, endLine, hlStart, hlEnd, quietDrawer) {
    const request = ++sourceRequest;
    const projectId = state.projectId;
    if (!state.projectId) return;
    const isFullFile = (startLine === null || startLine === undefined) && (endLine === null || endLine === undefined);
    try {
      const ev = encodeURIComponent(el("edge-view-select").value);
      const url = `/api/v1/projects/${encodeURIComponent(state.projectId)}/source?file=${encodeURIComponent(file)}&full=1&edge_view=${ev}`;
      const data = await apiFetch(url);
      if (request !== sourceRequest || projectId !== state.projectId) return;
      state.currentSource = {
        file: data.file,
        language: data.language,
        full: Boolean(data.full),
        totalLines: data.total_lines || (data.lines || []).length,
        startLine: data.start_line,
        endLine: data.end_line,
        lines: data.lines || [],
        hlStart: hlStart || null,
        hlEnd: hlEnd || hlStart || null,
      };
      updateSourceButtons();
      const totalLbl = data.total_lines ? ` · ${data.total_lines} lines` : "";
      el("source-path-badge").textContent = `${data.file} (${data.language}${isFullFile ? totalLbl : ""})`;
      const warn = el("source-warning");
      if (data.partial_warning) {
        warn.textContent = data.partial_warning;
        warn.classList.remove("hidden");
      } else {
        warn.classList.add("hidden");
      }
      renderSourceLines(data.lines || [], hlStart, hlEnd, el("source-find-input")?.value || "", data.language);
      syncStudioUrl(true);

      if (!quietDrawer) setSourcePeek(true);
    } catch (err) {
      el("source-viewer").textContent = err.message;
    }
  }

  async function refreshHistoryChips() {
    if (!state.projectId) return;
    const res = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/history`);
    const row = el("history-chips");
    clearEl(row);
    row.classList.toggle("hidden", !res.enabled || !(res.items || []).length);
    for (const h of (res.items || []).slice().reverse().slice(0, 8)) {
      const b = make("button", { cls: "chip-btn", type: "button", text: h.question });
      b.addEventListener("click", () => {
        el("ask-input").value = h.question;
        runAsk(h.question);
      });
      row.appendChild(b);
    }
  }

  // Quick Open Palette (Ctrl/Cmd + K)
  let quickOpenPreviousFocus = null;
  let recentQuickOpen = [];
  function closeQuickOpen() {
    el("quick-open-modal")?.classList.add("hidden");
    quickOpenPreviousFocus?.focus();
  }

  function openQuickOpen() {
    const mod = el("quick-open-modal");
    const inp = el("quick-open-input");
    if (!mod || !inp) return;
    quickOpenPreviousFocus = document.activeElement;
    mod.classList.remove("hidden");
    inp.value = "";
    renderQuickOpenResults("");
    setTimeout(() => inp.focus(), 30);
  }

  function renderQuickOpenResults(query) {
    const out = el("quick-open-results");
    if (!out) return;
    clearEl(out);
    const q = (query || "").trim().toLowerCase();
    const items = [];
    const askQuery = {
      label: `Ask about “${(query || "").trim()}”`,
      kind: "Ask",
      action: () => {
        switchWorkspaceTab("ask");
        el("ask-input").value = (query || "").trim();
        el("ask-input").focus();
      },
    };
    if (q && /[?]$/.test(q)) items.push(askQuery);
    if (!q) {
      for (const recent of recentQuickOpen.filter((r) => r.projectId === state.projectId)) items.push(recent);
    }

    // Built-in studio jumps
    const jumps = [
      { label: "Overview", kind: "view", action: () => switchWorkspaceTab("overview") },
      { label: "Explore architecture", kind: "view", action: () => switchWorkspaceTab("arch") },
      { label: "Learn", kind: "view", action: () => switchWorkspaceTab("learn-hub") },
      { label: "Workspace: Contextual Q&A", kind: "view", action: () => switchWorkspaceTab("ask") },
      { label: "Workspace: Intelligent Code Search & Quality Evaluation", kind: "view", action: () => switchWorkspaceTab("search-rag") },
      { label: "Workspace: Documentation Explorer", kind: "view", action: () => switchWorkspaceTab("wiki") },
      { label: "Workspace: Documentation Generator (README / Structured / Diff)", kind: "view", action: () => switchWorkspaceTab("docs") },
      { label: "Workspace: High-Risk Files, Change Impact & Doc Tracking", kind: "view", action: () => switchWorkspaceTab("impact") },
      { label: "Workspace: Health & Security Analysis", kind: "view", action: () => switchWorkspaceTab("improve") },
      { label: "Workspace: Architecture & Layers Diagram", kind: "view", action: () => switchWorkspaceTab("arch") },
      { label: "Workspace: Dependency Graph Explorer", kind: "view", action: () => switchWorkspaceTab("graph") },
      { label: "Workspace: Settings & Preferences", kind: "view", action: () => switchWorkspaceTab("settings") },
    ];
    for (const j of jumps) {
      if (!q || j.label.toLowerCase().includes(q)) items.push(j);
    }

    if (state.treeData && Array.isArray(state.treeData.files)) {
      for (const f of state.treeData.files) {
        if (NOISE_RE.test(f.path) && !q) continue;
        if (!q || f.path.toLowerCase().includes(q)) {
          items.push({
            label: f.path,
            kind: f.language,
            action: () => openSource(f.path, null, null),
          });
        }
        if (q) {
          for (const s of f.symbols || []) {
            if ((s.name || "").toLowerCase().includes(q) || (s.qualified_name || "").toLowerCase().includes(q)) {
              items.push({
                label: `${s.qualified_name} — ${f.path}:${s.start_line}`,
                kind: s.kind,
                action: () => {
                  state.sessionTarget = s.id;
                  openSource(f.path, Math.max(1, s.start_line - 3), (s.end_line || s.start_line) + 15, s.start_line, s.end_line);
                },
              });
            }
          }
        }
        if (items.length >= 35) break;
      }
    }

    if (q && !/[?]$/.test(q)) items.push(askQuery);
    const visible = items.slice(0, 29);
    if (q && !visible.includes(askQuery)) visible.push(askQuery);
    for (const it of visible) {
      const b = make("button", { cls: "nav-item-btn", type: "button" });
      b.appendChild(make("span", { text: it.label }));
      b.appendChild(make("span", { cls: "pill pill-muted", text: it.kind }));
      b.addEventListener("click", () => {
        recentQuickOpen = [{ ...it, projectId: state.projectId }, ...recentQuickOpen.filter((r) => r.label !== it.label)].slice(0, 5);
        closeQuickOpen();
        it.action();
      });
      out.appendChild(b);
    }
  }

  async function generateProjectWiki() {
    if (!state.projectId) return;
    const stBox = el("wiki-modal-status");
    clearEl(stBox);
    stBox.appendChild(make("p", { cls: "small-note", text: "Generating hierarchical Markdown wiki, offline HTML viewer & TechDocs…" }));
    try {
      const res = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/wiki`, { method: "POST" });
      clearEl(stBox);
      stBox.appendChild(make("div", { cls: "summary-banner", text: `Generated ${res.pages.length} wiki pages across ${res.modules_count} module(s).` }));
      const row = make("div", { cls: "btn-row" });
      const dlHtml = make("button", { cls: "btn-primary", type: "button", text: "Download Offline HTML Viewer" });
      dlHtml.addEventListener("click", () => {
        window.location.href = `/api/v1/projects/${encodeURIComponent(state.projectId)}/wiki/download?format=html`;
      });
      const dlMd = make("button", { cls: "btn-secondary", type: "button", text: "Download overview.md" });
      dlMd.addEventListener("click", () => {
        window.location.href = `/api/v1/projects/${encodeURIComponent(state.projectId)}/wiki/download?format=overview`;
      });
      const openReader = make("button", { cls: "btn-secondary", type: "button", text: "Open in Wiki Reader" });
      openReader.addEventListener("click", () => {
        el("wiki-modal").classList.add("hidden");
        switchWorkspaceTab("wiki");
      });
      row.append(openReader, dlHtml, dlMd);
      stBox.appendChild(row);
      stBox.appendChild(make("p", { cls: "small-note", text: `Saved on disk: ${res.wiki_dir}` }));
    } catch (err) {
      clearEl(stBox);
      stBox.appendChild(make("div", { cls: "inline-error", text: err.message }));
    }
  }

  // -------------------------------------------------------------------------
  // Event Wiring
  // -------------------------------------------------------------------------
  function setSourcePeek(open) {
    el("view-workspace")?.classList.toggle("source-peek-open", open);
    el("btn-peek-source")?.setAttribute("aria-expanded", String(open));
    el("pane-right")?.classList.remove("drawer-open");
  }

  function wireEvents() {
    el("btn-task-files")?.addEventListener("click", () => {
      if (window.innerWidth <= 1024) el("pane-left")?.classList.toggle("drawer-open");
      else el("view-workspace")?.classList.toggle("hide-left");
    });
    el("btn-peek-source")?.addEventListener("click", () => {
      setSourcePeek(!el("view-workspace")?.classList.contains("source-peek-open"));
    });
    function selectIntakeSource(source) {
      for (const button of document.querySelectorAll("[data-intake-source]")) {
        button.setAttribute("aria-pressed", String(button.dataset.intakeSource === source));
      }
      for (const name of ["local", "upload", "github"]) {
        el(`card-${name}`)?.classList.toggle("intake-selected", name === source);
      }
    }
    for (const button of document.querySelectorAll("[data-intake-source]")) {
      button.addEventListener("click", () => selectIntakeSource(button.dataset.intakeSource));
    }
    selectIntakeSource("local");
    el("btn-switch-project").addEventListener("click", () => {
      setView("landing");
      refreshProjects();
    });
    el("btn-recent-top").addEventListener("click", () => {
      setView("landing");
      refreshProjects();
    });
    el("btn-help").addEventListener("click", () => el("help-modal").classList.remove("hidden"));
    el("btn-close-help").addEventListener("click", () => el("help-modal").classList.add("hidden"));
    el("btn-settings-top")?.addEventListener("click", () => {
      if (state.projectId) {
        activateActivity("settings", "settings");
      }
    });
    el("btn-subview-back")?.addEventListener("click", () => {
      if (state.activeActivity === "learn") {
        switchWorkspaceTab("learn-hub");
      } else {
        switchWorkspaceTab("explore-hub");
      }
    });
    for (const card of document.querySelectorAll("[data-open-tab]")) {
      card.addEventListener("click", () => {
        const tgt = card.dataset.openTab;
        if (tgt) switchWorkspaceTab(tgt);
      });
    }
    el("settings-advanced-ai")?.addEventListener("toggle", (ev) => {
      if (ev.target.open) {
        document.dispatchEvent(new CustomEvent("repolens:tab-activated", { detail: { tab: "models" } }));
      }
    });
    el("btn-models-modal")?.addEventListener("click", () => {
      if (state.projectId) activateActivity("settings", "settings");
    });
    el("stale-banner-pill")?.addEventListener("click", () => {
      if (state.projectId) {
        switchWorkspaceTab("impact");
        el("btn-impact-diff-stale")?.click();
      }
    });
    el("btn-close-models").addEventListener("click", () => el("models-modal").classList.add("hidden"));
    el("btn-wiki-modal").addEventListener("click", () => el("wiki-modal").classList.remove("hidden"));
    el("btn-close-wiki").addEventListener("click", () => el("wiki-modal").classList.add("hidden"));
    el("btn-wiki-generate").addEventListener("click", generateProjectWiki);

    el("btn-quick-open")?.addEventListener("click", openQuickOpen);
    el("btn-close-quick-open")?.addEventListener("click", closeQuickOpen);
    el("quick-open-input")?.addEventListener("input", (ev) => renderQuickOpenResults(ev.target.value));
    el("quick-open-modal")?.addEventListener("keydown", (ev) => {
      const buttons = [...el("quick-open-results").querySelectorAll("button")];
      if (ev.key === "Escape") {
        ev.preventDefault();
        closeQuickOpen();
      } else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        const current = buttons.indexOf(document.activeElement);
        const next = ev.key === "ArrowDown" ? Math.min(current + 1, buttons.length - 1) : current - 1;
        (buttons[next] || el("quick-open-input")).focus();
      } else if (ev.key === "Enter" && document.activeElement === el("quick-open-input") && buttons.length) {
        ev.preventDefault();
        buttons[0].click();
      }
    });
    document.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
        ev.preventDefault();
        openQuickOpen();
      } else if (ev.key === "Escape") {
        el("quick-open-modal")?.classList.add("hidden");
      }
    });

    el("btn-theme-toggle").addEventListener("click", () => {
      if (window.RepoLensTheme) {
        window.RepoLensTheme.cycle();
      } else {
        const order = ["system", "light", "dark"];
        applyTheme(order[(order.indexOf(state.theme) + 1) % order.length]);
      }
    });

    el("top-project-select")?.addEventListener("change", (ev) => {
      const val = ev.target.value;
      if (val === "__intake__") {
        setView("landing");
        refreshProjects();
      } else if (val && val !== state.projectId) {
        openProject(val);
      }
    });

    el("btn-resume-latest")?.addEventListener("click", () => {
      const firstReady = (state.projects || []).find((p) => p.status === "ready");
      if (firstReady) openProject(firstReady.id);
    });

    el("btn-toggle-left")?.addEventListener("click", () => {
      if (window.innerWidth <= 1024) {
        el("pane-left")?.classList.toggle("drawer-open");
      } else {
        el("view-workspace").classList.toggle("hide-left");
      }
    });
    el("btn-toggle-right")?.addEventListener("click", () => {
      setSourcePeek(!el("view-workspace")?.classList.contains("source-peek-open"));
    });
    el("btn-close-left-drawer")?.addEventListener("click", () => el("pane-left")?.classList.remove("drawer-open"));
    el("btn-close-right-drawer")?.addEventListener("click", () => setSourcePeek(false));

    el("btn-try-demo").addEventListener("click", async () => {
      const res = await apiFetch("/api/v1/projects/demo", { method: "POST" });
      if (res && res.job) {
        startJobMonitor(res.project, res.job);
      } else if (res && res.project) {
        await openProject(res.project.id);
      }
    });
    el("btn-clear-projects").addEventListener("click", async () => {
      if (!window.confirm("Delete all indexed projects and their stored data? This cannot be undone. Local source folders are preserved.")) return;
      await apiFetch("/api/v1/projects/clear", { method: "POST" });
      await refreshProjects();
    });

    el("btn-folder-upload")?.addEventListener("click", async () => {
      showError("upload-error", "");
      if (typeof window.showDirectoryPicker === "function") {
        try {
          const dirHandle = await window.showDirectoryPicker({ mode: "read" });
          const collected = [];
          await collectDirectoryFiles(dirHandle, dirHandle.name, collected);
          state.pendingZipFile = null;
          state.pendingUploadFiles = collected;
          updateUploadPreview();
          return;
        } catch (err) {
          if (err && err.name === "AbortError") return;
          /* Fall back to webkitdirectory input if showDirectoryPicker is blocked */
        }
      }
      el("input-folder-upload")?.click();
    });
    el("input-folder-upload").addEventListener("change", (ev) => handleSelectedFolderFiles(ev.target.files));
    el("input-zip-upload").addEventListener("change", (ev) => {
      state.pendingUploadFiles = [];
      state.pendingZipFile = (ev.target.files && ev.target.files[0]) || null;
      updateUploadPreview();
    });
    el("upload-include-all").addEventListener("change", updateUploadPreview);
    el("btn-start-upload").addEventListener("click", startUploadFlow);
    el("btn-clear-upload").addEventListener("click", () => {
      state.pendingUploadFiles = [];
      state.pendingZipFile = null;
      updateUploadPreview();
    });

    const dz = el("upload-dropzone");
    dz.addEventListener("dragover", (ev) => {
      ev.preventDefault();
      dz.classList.add("dragover");
    });
    dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
    dz.addEventListener("drop", (ev) => {
      ev.preventDefault();
      dz.classList.remove("dragover");
      const files = ev.dataTransfer ? Array.from(ev.dataTransfer.files || []) : [];
      if (files.length === 1 && files[0].name.toLowerCase().endsWith(".zip")) {
        state.pendingUploadFiles = [];
        state.pendingZipFile = files[0];
        updateUploadPreview();
      } else if (files.length) {
        handleSelectedFolderFiles(files);
      }
    });

    el("btn-local-browse").addEventListener("click", async () => {
      showError("local-error", "");
      const btn = el("btn-local-browse");
      const prevLabel = btn.textContent;
      btn.disabled = true;
      btn.textContent = "Opening folder dialog…";
      try {
        const res = await apiFetch("/api/v1/intake/local/pick", { method: "POST" });
        if (res.status === "ok" && res.path) {
          el("input-local-path").value = res.path;
          await scanLocalInput();
        } else if (res.status === "unavailable") {
          showError("local-error", res.reason);
        }
      } catch (err) {
        showError("local-error", err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = prevLabel;
      }
    });
    el("btn-local-scan").addEventListener("click", scanLocalInput);
    el("btn-local-open").addEventListener("click", openLocalInput);

    el("btn-gh-connect")?.addEventListener("click", () => {
      showError("gh-error", "");
      if (!ghOAuthConfigured) {
        const patDet = el("gh-pat-fallback");
        if (patDet) patDet.open = true;
        showError(
          "gh-error",
          "GitHub OAuth is not configured on this server (set REPOLENS_GITHUB_CLIENT_ID and REPOLENS_GITHUB_CLIENT_SECRET), or enter an access token below."
        );
        return;
      }
      const incPriv = el("gh-include-private")?.checked ? "1" : "0";
      window.location.assign(`/api/v1/intake/github/oauth/start?include_private=${incPriv}`);
    });
    el("btn-gh-change")?.addEventListener("click", () => {
      el("gh-ref-panel")?.classList.add("hidden");
      el("gh-signed-in-box")?.classList.remove("hidden");
    });
    el("gh-visibility-filter")?.addEventListener("change", () => loadGitHubUserRepos(false));
    el("btn-gh-load-more")?.addEventListener("click", () => {
      ghRepoPage += 1;
      loadGitHubUserRepos(true);
    });
    el("btn-gh-inspect")?.addEventListener("click", inspectGitHubUrl);
    el("btn-gh-preview-tree")?.addEventListener("click", async () => {
      const sel = el("gh-branch-select");
      const res = await apiFetch("/api/v1/intake/github/tree", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ owner: sel.dataset.owner, repo: sel.dataset.repo, ref: sel.value || "HEAD" }),
      });
      const ul = el("gh-tree-preview");
      clearEl(ul);
      ul.classList.remove("hidden");
      for (const item of (res.entries || []).slice(0, 60)) {
        ul.appendChild(make("li", { text: `${item.type}: ${item.path}` }));
      }
    });
    el("btn-gh-import")?.addEventListener("click", async () => {
      showError("gh-error", "");
      try {
        const res = await apiFetch("/api/v1/intake/github/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            url: el("input-gh-url").value.trim(),
            ref: el("gh-branch-select").value || null,
            use_system_credentials: el("gh-use-sys-creds").checked,
          }),
        });
        startJobMonitor(res.project, res.job);
      } catch (err) {
        showError("gh-error", err.message);
      }
    });
    el("btn-gh-signin")?.addEventListener("click", async () => {
      showError("gh-error", "");
      const tok = el("input-gh-token").value.trim();
      el("input-gh-token").value = "";
      try {
        await apiFetch("/api/v1/intake/github/token", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: tok }),
        });
        await refreshGitHubAuthStatus();
      } catch (err) {
        showError("gh-error", err.message);
      }
    });
    el("btn-gh-signout")?.addEventListener("click", async () => {
      await apiFetch("/api/v1/intake/github/signout", { method: "POST" });
      await refreshGitHubAuthStatus();
    });
    el("input-gh-repo-filter")?.addEventListener("input", () => loadGitHubUserRepos(false));

    el("btn-prog-cancel").addEventListener("click", async () => {
      if (!state.activeJobId) return;
      await apiFetch(`/api/v1/jobs/${encodeURIComponent(state.activeJobId)}/cancel`, { method: "POST" });
      await pollActiveJob();
    });
    el("btn-prog-back").addEventListener("click", () => {
      if (state.pollTimer) clearInterval(state.pollTimer);
      setView("landing");
      refreshProjects();
    });
    el("btn-start-asking").addEventListener("click", () => {
      if (state.projectId) openProject(state.projectId);
    });

    el("btn-reindex").addEventListener("click", async () => {
      if (!state.projectId) return;
      const res = await apiFetch(`/api/v1/projects/${encodeURIComponent(state.projectId)}/reindex`, { method: "POST" });
      startJobMonitor(res.project, res.job);
    });
    el("tree-filter").addEventListener("input", () => {
      if (state.treeData) renderFileTree(state.treeData.files || []);
    });
    for (const qbtn of document.querySelectorAll("button[data-tree-mode]")) {
      qbtn.addEventListener("click", () => {
        state.treeFilterMode = qbtn.dataset.treeMode || "prod";
        for (const b of document.querySelectorAll("button[data-tree-mode]")) {
          b.classList.toggle("active", b === qbtn);
        }
        if (state.treeData) renderFileTree(state.treeData.files || []);
      });
    }

    for (const ab of document.querySelectorAll(".activity-btn")) {
      ab.addEventListener("click", () => activateActivity(ab.dataset.activity || "ask"));
    }
    for (const btn of document.querySelectorAll(".tab-btn")) {
      btn.addEventListener("click", () => switchWorkspaceTab(btn.dataset.tab));
    }

    el("ask-form").addEventListener("submit", (ev) => {
      ev.preventDefault();
      runAsk(el("ask-input").value);
    });
    for (const stBtn of document.querySelectorAll(".ask-starter-btn")) {
      stBtn.addEventListener("click", () => {
        const prompt = stBtn.dataset.askPrompt || "";
        if (!prompt) return;
        const inp = el("ask-input");
        if (inp) inp.value = prompt;
        runAsk(prompt);
      });
    }

    el("btn-ask-ollama")?.addEventListener("click", runOllamaSynthesis);
    el("btn-ask-save")?.addEventListener("click", saveCurrentChat);
    el("btn-chat-new")?.addEventListener("click", () => {
      state.activeChatId = null;
      state.askTurns = [];
      state.sessionTarget = null;
      state.lastResultNodeId = null;
      state.lastAskData = null;
      state.lastQuestion = "";
      renderAskThread();
      el("ask-answer-area").classList.add("hidden");
      el("ask-empty-state").classList.remove("hidden");
      refreshSavedChatsList();
    });
    el("btn-ask-clear")?.addEventListener("click", () => {
      state.askTurns = [];
      state.sessionTarget = null;
      state.lastResultNodeId = null;
      state.lastAskData = null;
      state.lastQuestion = "";
      renderAskThread();
      el("ask-answer-area").classList.add("hidden");
      el("ask-empty-state").classList.remove("hidden");
    });
    el("btn-ask-export-md")?.addEventListener("click", () => {
      const md = state.askTurns
        .map((t) => `## Q: ${t.question}\n*${t.timestamp} · ${t.response?.system_used || ""}*\n\n${t.response?.answer_summary || ""}\n`)
        .join("\n---\n\n");
      downloadBlob("repolens-qa-session.md", md, "text/markdown;charset=utf-8");
      showToast("Exported Q&A session as Markdown");
    });
    el("btn-ask-export-json")?.addEventListener("click", () => {
      downloadBlob("repolens-qa-session.json", JSON.stringify(state.askTurns, null, 2), "application/json");
      showToast("Exported Q&A session as JSON");
    });

    el("btn-search-instead").addEventListener("click", () => {
      if (state.lastQuestion) runAsk(state.lastQuestion, { search_instead: true });
    });
    el("btn-toggle-evidence")?.addEventListener("click", () => {
      const list = el("ask-results-list");
      const btn = el("btn-toggle-evidence");
      if (!list || !btn) return;
      const nowHidden = list.classList.toggle("hidden");
      btn.textContent = `${nowHidden ? "Show" : "Hide"} Evidences (${list.children.length})`;
    });

    el("btn-nb-refresh").addEventListener("click", () => loadNeighbourhood());
    el("nb-depth")?.addEventListener("change", () => loadNeighbourhood());
    el("nb-status")?.addEventListener("change", () => loadNeighbourhood());
    el("nb-kind")?.addEventListener("change", () => loadNeighbourhood());
    el("btn-nb-find")?.addEventListener("click", () => {
      const q = el("nb-search-input")?.value || "";
      const nid = findSymbolNodeIdByQuery(q);
      if (nid) loadNeighbourhood(nid);
      else showToast("No matching symbol found for Graph focus");
    });
    el("btn-nb-lightbox")?.addEventListener("click", () => {
      const svg = el("graph-canvas")?.querySelector("svg");
      if (svg && window.RepoLensGraph) window.RepoLensGraph.openSvgLightbox(svg);
    });
    el("btn-card-load").addEventListener("click", loadCardView);
    el("btn-card-copy")?.addEventListener("click", () => {
      if (state.lastCardMarkdown && navigator.clipboard) {
        navigator.clipboard.writeText(state.lastCardMarkdown);
        showToast("Copied card Markdown");
      }
    });

    el("btn-src-copy")?.addEventListener("click", () => {
      const txt = (state.currentSource.lines || []).map((l) => l.text).join("\n");
      if (txt && navigator.clipboard) {
        navigator.clipboard.writeText(txt);
        showToast("Copied visible source lines");
      }
    });
    el("btn-src-doc")?.addEventListener("click", () => {
      if (!state.currentSource.file) return;
      const source = state.currentSource;
      const file = (state.treeData?.files || []).find((f) => f.path === source.file);
      const symbol = source.hlStart && (file?.symbols || [])
        .filter((s) => ["function", "method"].includes(s.kind) && s.start_line <= source.hlStart && s.end_line >= source.hlStart)
        .sort((a, b) => (a.end_line - a.start_line) - (b.end_line - b.start_line))[0];
      el("docs-type-select").value = symbol ? "function_block" : "file_block";
      el("docs-target-input").value = symbol ? symbol.id : source.file;
      switchWorkspaceTab("docs");
      el("btn-docs-generate")?.click();
    });
    el("btn-src-lesson")?.addEventListener("click", () => {
      if (!state.currentSource.file) return;
      document.dispatchEvent(new CustomEvent("repolens:source-lesson", { detail: { file: state.currentSource.file } }));
      switchWorkspaceTab("read");
      el("pane-right")?.classList.remove("drawer-open");
    });
    el("btn-src-ask")?.addEventListener("click", () => {
      if (!state.currentSource.file) return;
      switchWorkspaceTab("ask");
      el("ask-input").value = `Explain ${state.currentSource.file}`;
      el("ask-input").focus();
      el("pane-right")?.classList.remove("drawer-open");
    });
    el("source-find-input")?.addEventListener("input", (ev) => {
      const s = state.currentSource;
      if (s.lines.length) renderSourceLines(s.lines, s.hlStart, s.hlEnd, ev.target.value);
    });

    el("chk-history-optin").addEventListener("change", async (ev) => {
      state.historyEnabled = Boolean(ev.target.checked);
      await apiFetch("/api/v1/history/toggle", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: state.historyEnabled }),
      });
      await refreshHistoryChips();
    });
  }

  async function init() {
    initTheme();
    updateSourceButtons();
    wireEvents();
    applyOfflineBanner(Boolean(BOOT_CFG.offline), BOOT_CFG.offline_reason);
    try {
      state.intakeConfig = await apiFetch("/api/v1/intake/config");
      applyOfflineBanner(Boolean(state.intakeConfig.offline), state.intakeConfig.offline_reason);
    } catch (_err) {
      /* ignore */
    }
    await refreshProjects();
    await refreshGitHubAuthStatus();

    const h = await apiFetch("/api/v1/health").catch(() => null);
    if (h) updateOperatingModeIndicator(h);
    const ms = await apiFetch("/api/v1/models/status").catch(() => null);
    if (ms) updateOperatingModeIndicator(ms);

    const qp = new URLSearchParams(window.location.search || "");
    const reqProject = qp.get("project");
    const reqTab = qp.get("tab");
    const reqFile = qp.get("file");
    const reqLine = Number(qp.get("line") || "1") || 1;
    const reqDemo = qp.get("demo") === "1";
    const reqView = qp.get("view");

    window.addEventListener("popstate", async (ev) => {
      const st = ev.state;
      state.isPopState = true;
      try {
        if (!st || st.viewMode === "landing") {
          setView("landing", { skipHistory: true });
          await refreshProjects();
        } else if (st.viewMode === "workspace" && st.projectId) {
          if (state.projectId !== st.projectId) {
            await openProject(st.projectId, { skipHistory: true });
          } else {
            setView("workspace", { skipHistory: true });
          }
          if (st.activeTab) switchWorkspaceTab(st.activeTab, { skipHistory: true });
          if (st.file) {
            await openSource(st.file, Math.max(1, (st.line || 1) - 10), (st.line || 1) + 40, st.line || 1, st.line || 1, true);
          }
        }
      } finally {
        state.isPopState = false;
      }
    });

    if (reqDemo) {
      try {
        const res = await apiFetch("/api/v1/projects/demo", { method: "POST" });
        if (res && res.project) {
          if (res.job) {
            setView("landing", { replace: true });
            startJobMonitor(res.project, res.job, { autoTab: reqTab || "overview" });
            return;
          }
          await openProject(res.project.id, { replace: true });
          switchWorkspaceTab(reqTab || "overview", { replace: true });
          return;
        }
      } catch (_err) {
        showToast("Could not auto-start demo project; choose or upload a repository.");
      }
    }

    if (reqView === "intake") {
      setView("landing", { replace: true });
      return;
    }

    const openTarget = reqProject || (h && h.status === "ready" && h.active_project_id);
    if (openTarget) {
      try {
        await openProject(openTarget, { replace: true });
        if (reqTab) switchWorkspaceTab(reqTab, { replace: true });
        if (reqFile) {
          await openSource(reqFile, Math.max(1, reqLine - 10), reqLine + 40, reqLine, reqLine, true);
        }
        return;
      } catch (_err) {
        if (reqProject) showToast(`Project '${reqProject}' unavailable — choose a repository below.`);
        setView("landing", { replace: true });
        return;
      }
    }

    if (h && h.status === "indexing" && h.indexing) {
      const p = state.projects.find((x) => x.id === h.active_project_id) || {
        id: h.active_project_id,
        name: h.root_name || "Indexing…",
      };
      startJobMonitor(p, h.indexing);
    } else {
      setView("landing", { replace: true });
    }
  }

  window.RepoLensApp = {
    apiFetch,
    openSource,
    showToast,
    downloadBlob,
    switchWorkspaceTab,
    activateActivity,
    appendFormattedInline,
    renderMarkdownToElement,
    friendlyBadge,
    updateOperatingModeIndicator,
    getTreeFiles: () => (state.treeData && state.treeData.files) || [],
    getCurrentSource: () => state.currentSource,
    getProjectId: () => state.projectId,
  };

  window.addEventListener("DOMContentLoaded", init);
})();
