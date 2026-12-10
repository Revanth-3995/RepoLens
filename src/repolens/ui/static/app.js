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
    learn: { group: "Learn", title: "Guided Path", desc: "Ordered repository learning path with local persistent progress" },
    read: { group: "Learn", title: "Lessons & Read", desc: "Predict-first line, file, class, and function walkthroughs" },
    practice: { group: "Learn", title: "Practice Quiz", desc: "Adaptive spaced-repetition quiz items grounded in indexed AST facts" },
    interview: { group: "Learn", title: "Interview Prep", desc: "Role-calibrated repository walkthroughs and explain-back verification" },
    design: { group: "Learn", title: "System Design", desc: "Detected architectural building blocks mapped to system design drills" },
    models: { group: "AI & Configure", title: "Local AI Engine", desc: "Operating modes, local model configuration, prompt templates, and search engines" },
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
  function appendFormattedInline(parent, text, onFileRef) {
    const raw = String(text || "");
    const re = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\.md\))/g;
    let last = 0;
    let m;
    while ((m = re.exec(raw)) !== null) {
      if (m.index > last) {
        parent.appendChild(document.createTextNode(raw.slice(last, m.index)));
      }
      const tok = m[0];
      if (tok.startsWith("`") && tok.endsWith("`")) {
        const inner = tok.slice(1, -1);
        const refMatch = inner.match(/^([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(\d+)(?:-(\d+))?$/);
        if (refMatch && typeof onFileRef === "function") {
          const btn = make("button", { cls: "btn-link", type: "button", text: inner });
          const ln = Number(refMatch[2] || 1);
          const lnEnd = Number(refMatch[3] || ln);
          btn.addEventListener("click", () => onFileRef(refMatch[1], Math.max(1, ln - 4), lnEnd + 18, ln, lnEnd));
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
      parent.appendChild(document.createTextNode(raw.slice(last)));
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
    document.body.classList.toggle("in-workspace", mode === "workspace");
    if (!opts || !opts.skipHistory) {
      syncStudioUrl(Boolean(opts && opts.replace));
    }
  }

  // Activity Rail + Sub-tab Switcher
  const ACTIVITY_DEFAULT_TAB = {
    explore: "overview",
    ask: "ask",
    docs: "wiki",
    impact: "impact",
    learn: "learn",
    models: "models",
  };

  function activateActivity(actName, targetTabOverride) {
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

  function switchWorkspaceTab(tabName, opts) {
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
      for (const b of document.querySelectorAll(".tab-btn")) {
        b.classList.toggle("active", b === targetBtn);
      }
      for (const panel of document.querySelectorAll(".tab-panel")) {
        const isTarget = panel.id === `tab-${tabName}`;
        panel.classList.toggle("active", isTarget);
        panel.classList.toggle("hidden", !isTarget);
      }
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
    if (pill) {
      if (state.operatingMode === "local_llm" && state.ollamaModel) {
        pill.className = "pill pill-llm";
        pill.textContent = `Local AI · ${state.ollamaModel}`;
      } else if (state.operatingMode === "retrieval") {
        pill.className = "pill pill-info";
        pill.textContent = "Hybrid Search";
      } else {
        pill.className = "pill pill-safe";
        pill.textContent = "Static · Zero AI";
      }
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
        resumeBtn.textContent = `Resume ${readyProjects[0].name} ->`;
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
      container.appendChild(
        make("p", {
          cls: "small-note",
          text: "No recent projects yet. Upload a codebase, open a local folder, connect GitHub, or try the demo.",
        })
      );
      return;
    }

    for (const p of state.projects) {
      const card = make("div", { cls: "proj-card" });
      const head = make("div", { cls: "card-head" });
      head.appendChild(make("strong", { text: p.name }));
      head.appendChild(make("span", { cls: "pill pill-muted", text: p.source_type }));
      card.appendChild(head);

      const langs = p.languages || [];
      const langSummary = langs.length > 5 ? `${langs.slice(0, 4).join(", ")} +${langs.length - 4}` : langs.join(", ");
      const meta = make("div", {
        cls: "small-note",
        text: `${langSummary || "no languages"} · ${p.files_count || 0} files · ${p.functions_count || 0} functions · ${formatBytes(p.disk_bytes)}`,
        title: langs.join(", "),
      });
      card.appendChild(meta);

      if (p.source_detail) {
        card.appendChild(make("div", { cls: "small-note", text: p.source_detail }));
      }
      if (p.schema_mismatch) {
        card.appendChild(
          make("div", {
            cls: "inline-warn",
            text: "Schema version changed — click Re-index after opening.",
          })
        );
      }

      const row = make("div", { cls: "btn-row" });
      const btnOpen = make("button", { cls: "btn-primary", text: "Open", type: "button" });
      btnOpen.addEventListener("click", () => openProject(p.id));
      const btnRen = make("button", { cls: "btn-secondary", text: "Rename", type: "button" });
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
      const btnDel = make("button", { cls: "btn-secondary", text: "Delete", type: "button" });
      btnDel.addEventListener("click", async () => {
        await apiFetch(`/api/v1/projects/${encodeURIComponent(p.id)}`, { method: "DELETE" });
        if (state.projectId === p.id) state.projectId = null;
        await refreshProjects();
      });

      row.append(btnOpen, btnRen, btnDel);
      card.appendChild(row);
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
    if (offline) {
      el("card-github").classList.add("card-disabled");
      el("gh-enabled-body").classList.add("hidden");
      el("gh-disabled-banner").classList.remove("hidden");
      el("gh-disabled-banner").textContent = reason || "GitHub import is disabled in offline mode.";
      el("gh-mode-badge").textContent = "Disabled (offline)";
    } else {
      el("card-github").classList.remove("card-disabled");
      el("gh-enabled-body").classList.remove("hidden");
      el("gh-disabled-banner").classList.add("hidden");
    }
  }

  async function refreshGitHubAuthStatus() {
    if (BOOT_CFG.offline) return;
    try {
      const st = await apiFetch("/api/v1/intake/github/status");
      const signed = Boolean(st.signed_in);
      el("gh-signed-out-box").classList.toggle("hidden", signed);
      el("gh-signed-in-box").classList.toggle("hidden", !signed);
      if (signed) {
        el("gh-user-login").textContent = st.user_login || "authenticated";
        await loadGitHubUserRepos();
      }
    } catch (_err) {
      /* ignore */
    }
  }

  async function loadGitHubUserRepos() {
    const q = el("input-gh-repo-filter").value.trim();
    const list = el("gh-repos-list");
    clearEl(list);
    try {
      const res = await apiFetch(`/api/v1/intake/github/repos?q=${encodeURIComponent(q)}`);
      for (const r of res.repos || []) {
        const li = make("li");
        const btn = make("button", {
          cls: "btn-link",
          type: "button",
          text: `${r.full_name} [${r.private ? "private" : "public"}] (${r.default_branch})`,
        });
        btn.addEventListener("click", () => {
          el("input-gh-url").value = r.full_name;
          inspectGitHubUrl();
        });
        li.appendChild(btn);
        list.appendChild(li);
      }
    } catch (err) {
      showError("gh-error", err.message);
    }
  }

  async function inspectGitHubUrl() {
    showError("gh-error", "");
    const raw = el("input-gh-url").value.trim();
    if (!raw) {
      showError("gh-error", "Paste a GitHub repository URL or owner/repo first.");
      return;
    }
    try {
      const info = await apiFetch("/api/v1/intake/github/inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: raw }),
      });
      el("gh-ref-panel").classList.remove("hidden");
      el("gh-repo-meta").textContent = `${info.full_name} · ${(info.size_kb / 1024).toFixed(1)} MB · ${info.private ? "private" : "public"}`;
      const sel = el("gh-branch-select");
      clearEl(sel);
      const refs = Array.from(new Set([info.parsed_ref, info.default_branch].concat(info.branches || [], info.tags || []))).filter(Boolean);
      for (const r of refs) {
        const opt = make("option", { text: r });
        opt.value = r;
        if (r === info.parsed_ref) opt.selected = true;
        sel.appendChild(opt);
      }
      sel.dataset.owner = info.owner;
      sel.dataset.repo = info.repo;
      el("gh-tree-preview").classList.add("hidden");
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
        if (job.stage === "ready" && state.pendingAutoTab) {
          const tgtTab = state.pendingAutoTab;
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
    el("prog-bar-fill").style.width = `${Math.max(5, Number(job.percent || 0))}%`;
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
    setView("workspace", opts);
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
      state.treeData = treeResp;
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
      fBtn.addEventListener("click", () => openSource(f.path, 1, 180));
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
    const historyCtx = state.askTurns.slice(-4).map((t) => ({
      question: t.question,
      summary: t.response ? t.response.answer_summary : "",
      resolved_target: t.response && t.response.selected_symbol ? t.response.selected_symbol.qualified_name : null,
      primary_file: t.response && (t.response.results || [])[0] ? t.response.results[0].file : null,
    }));

    const payload = {
      question: state.lastQuestion,
      edge_view: el("edge-view-select").value || "native",
      system: el("system-select").value || "auto",
      selected_node_id: opts.selected_node_id || null,
      session_target: state.sessionTarget || null,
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

    if (data.selected_symbol && data.selected_symbol.node_id) {
      state.sessionTarget = data.selected_symbol.node_id;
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
    if (Array.isArray(data.structured_fields) && data.structured_fields.length) {
      for (const f of data.structured_fields) {
        const block = make("div", { cls: "sec-block" });
        block.appendChild(make("span", { cls: "sec-label", text: f.label }));
        const valWrap = make("div", { cls: "sec-text" });
        if (f.file) {
          const btn = make("button", { cls: "btn-link", type: "button", text: f.value });
          btn.addEventListener("click", () =>
            openSource(f.file, Math.max(1, (f.line || 1) - 5), (f.line || 1) + 25, f.line || 1, f.line || 1)
          );
          valWrap.appendChild(btn);
        } else {
          appendFormattedInline(valWrap, f.value, openSource);
        }
        block.appendChild(valWrap);
        sumBox.appendChild(block);
      }
    } else {
      appendFormattedInline(sumBox, data.answer_summary || "", openSource);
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
    if (sec.resolved_items || sec.possible_items) {
      renderEdgeGroupSection(secBox, "Resolved links", sec.resolved_items || []);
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

  function renderEdgeGroupSection(parent, heading, items) {
    if (!items || !items.length) return;
    parent.appendChild(make("div", { cls: "small-note", text: `${heading} (${items.length}):` }));
    const ul = make("ul", { cls: "stmt-list" });
    for (const it of items.slice(0, 12)) {
      const li = make("li");
      li.appendChild(
        make("span", {
          text: `${it.src_label} -> ${it.dst_label} (${String(it.kind || "").toLowerCase()} · ${String(it.status || "").toLowerCase()}) `,
        })
      );
      if (it.call_site_file) {
        const b = make("button", {
          cls: "btn-link",
          type: "button",
          text: `${it.call_site_file}:${it.call_site_line || 1}`,
        });
        b.addEventListener("click", () =>
          openSource(it.call_site_file, Math.max(1, (it.call_site_line || 1) - 5), (it.call_site_line || 1) + 15, it.call_site_line, it.call_site_line)
        );
        li.appendChild(b);
      }
      ul.appendChild(li);
    }
    parent.appendChild(ul);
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
    left.appendChild(make("span", { cls: "small-note", text: `  ${r.file}:${r.start_line}-${r.end_line}` }));
    head.appendChild(left);

    const badges = make("div", { cls: "btn-row" });
    badges.appendChild(make("span", { cls: "pill pill-muted", text: r.language }));
    badges.appendChild(make("span", { cls: "pill pill-info", text: `score ${Number(r.score || 0).toFixed(3)}` }));
    if (r.content_verified) badges.appendChild(make("span", { cls: "pill pill-safe", text: "Verified" }));
    head.appendChild(badges);
    card.appendChild(head);

    if (r.body_excerpt) card.appendChild(make("pre", { cls: "code-pre", text: r.body_excerpt }));

    const ev = r.evidence;
    if (ev) {
      const det = make("details", { cls: "sub-box" });
      det.appendChild(make("summary", { text: "Evidence bundle (paths & matched terms)" }));
      if ((ev.selected_path || []).length) {
        const plist = make("ul", { cls: "stmt-list" });
        for (const step of ev.selected_path) {
          plist.appendChild(
            make("li", {
              text: `${step.src_label} -> ${step.dst_label} (${step.kind}, ${step.status}, conf=${step.confidence}) @ ${step.call_site_file}:${step.call_site_line || 1}`,
            })
          );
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
    wrap.appendChild(make("h3", { text: `Repository Intelligence: ${card.root_name}` }));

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

    if ((card.top_hubs || []).length) {
      const hCard = make("div", { cls: "learn-card" });
      hCard.appendChild(make("h4", { text: "Architectural Hubs (Function PageRank)" }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const h of card.top_hubs.slice(0, 15)) {
        const li = make("li");
        const b = make("button", { cls: "btn-link", type: "button", text: `${h.qualified_name} (${h.file})` });
        b.addEventListener("click", () => openSource(h.file, 1, 140));
        li.appendChild(b);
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
    const data = await apiFetch(
      `/api/v1/projects/${encodeURIComponent(state.projectId)}/neighbourhood?node_id=${encodeURIComponent(targetId)}&depth=${encodeURIComponent(el("nb-depth").value)}&max_nodes=32&statuses=${encodeURIComponent(el("nb-status").value)}&kinds=${encodeURIComponent(kindVal)}&edge_view=${encodeURIComponent(el("edge-view-select").value)}`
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
    for (const id of ["btn-src-copy", "btn-src-explain", "btn-src-doc", "btn-src-impact"]) {
      const btn = el(id);
      if (btn) btn.disabled = !hasFile;
    }
  }

  function renderSourceLines(lines, hlStart, hlEnd, queryTxt) {
    const viewer = el("source-viewer");
    clearEl(viewer);
    const tbl = make("table", { cls: "src-table" });
    const tbody = make("tbody");
    const q = (queryTxt || "").trim().toLowerCase();
    let matchCount = 0;

    for (const item of lines || []) {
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
      const codeTd = make("td", { cls: "src-code", text: item.text });
      tr.append(lnTd, codeTd);
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    viewer.appendChild(tbl);
    const cntEl = el("source-find-count");
    if (cntEl) cntEl.textContent = q ? `${matchCount} match(es)` : "";
  }

  async function openSource(file, startLine, endLine, hlStart, hlEnd, quietDrawer) {
    if (!state.projectId) return;
    try {
      const data = await apiFetch(
        `/api/v1/projects/${encodeURIComponent(state.projectId)}/source?file=${encodeURIComponent(file)}&start_line=${startLine}&end_line=${endLine}&edge_view=${encodeURIComponent(el("edge-view-select").value)}`
      );
      state.currentSource = {
        file: data.file,
        startLine: data.start_line,
        endLine: data.end_line,
        lines: data.lines || [],
        hlStart,
        hlEnd,
      };
      updateSourceButtons();
      el("source-path-badge").textContent = `${data.file} (${data.language})`;
      const warn = el("source-warning");
      if (data.partial_warning) {
        warn.textContent = data.partial_warning;
        warn.classList.remove("hidden");
      } else {
        warn.classList.add("hidden");
      }
      renderSourceLines(data.lines || [], hlStart, hlEnd, el("source-find-input")?.value || "");
      syncStudioUrl(true);

      // Auto-open compact right drawer on narrow screens when explicitly inspecting a file
      if (!quietDrawer && window.innerWidth <= 1024) {
        el("pane-right")?.classList.add("drawer-open");
      }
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
  function openQuickOpen() {
    const mod = el("quick-open-modal");
    const inp = el("quick-open-input");
    if (!mod || !inp) return;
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

    // Built-in studio jumps
    const jumps = [
      { label: "Workspace: Contextual Q&A", kind: "view", action: () => switchWorkspaceTab("ask") },
      { label: "Workspace: Intelligent Code Search & Quality Evaluation", kind: "view", action: () => switchWorkspaceTab("search-rag") },
      { label: "Workspace: Documentation Explorer", kind: "view", action: () => switchWorkspaceTab("wiki") },
      { label: "Workspace: Documentation Generator (README / Structured / Diff)", kind: "view", action: () => switchWorkspaceTab("docs") },
      { label: "Workspace: High-Risk Files, Change Impact & Doc Tracking", kind: "view", action: () => switchWorkspaceTab("impact") },
      { label: "Workspace: Health & Security Analysis", kind: "view", action: () => switchWorkspaceTab("improve") },
      { label: "Workspace: Architecture & Layers Diagram", kind: "view", action: () => switchWorkspaceTab("arch") },
      { label: "Workspace: Dependency Graph Explorer", kind: "view", action: () => switchWorkspaceTab("graph") },
      { label: "Workspace: Local AI Engine & Model Configuration", kind: "view", action: () => switchWorkspaceTab("models") },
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
            action: () => openSource(f.path, 1, 180),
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

    for (const it of items.slice(0, 30)) {
      const b = make("button", { cls: "nav-item-btn", type: "button" });
      b.appendChild(make("span", { text: it.label }));
      b.appendChild(make("span", { cls: "pill pill-muted", text: it.kind }));
      b.addEventListener("click", () => {
        el("quick-open-modal").classList.add("hidden");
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
  function wireEvents() {
    el("btn-home").addEventListener("click", () => {
      setView("landing");
      refreshProjects();
    });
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
    el("btn-models-modal").addEventListener("click", () => {
      if (state.projectId) {
        activateActivity("models", "models");
      } else {
        el("models-modal").classList.remove("hidden");
        document.dispatchEvent(new CustomEvent("repolens:load-models-modal"));
      }
    });
    el("mode-indicator-pill")?.addEventListener("click", () => {
      if (state.projectId) {
        activateActivity("models", "models");
      }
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
    el("btn-close-quick-open")?.addEventListener("click", () => el("quick-open-modal").classList.add("hidden"));
    el("quick-open-input")?.addEventListener("input", (ev) => renderQuickOpenResults(ev.target.value));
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
      if (window.innerWidth <= 1024) {
        el("pane-right")?.classList.toggle("drawer-open");
      } else {
        el("view-workspace").classList.toggle("hide-right");
      }
    });
    el("btn-close-left-drawer")?.addEventListener("click", () => el("pane-left")?.classList.remove("drawer-open"));
    el("btn-close-right-drawer")?.addEventListener("click", () => el("pane-right")?.classList.remove("drawer-open"));

    el("btn-try-demo").addEventListener("click", async () => {
      const res = await apiFetch("/api/v1/projects/demo", { method: "POST" });
      if (res && res.job) {
        startJobMonitor(res.project, res.job);
      } else if (res && res.project) {
        await openProject(res.project.id);
      }
    });
    el("btn-clear-projects").addEventListener("click", async () => {
      await apiFetch("/api/v1/projects/clear", { method: "POST" });
      await refreshProjects();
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
      }
    });
    el("btn-local-scan").addEventListener("click", scanLocalInput);
    el("btn-local-open").addEventListener("click", openLocalInput);

    el("btn-gh-inspect").addEventListener("click", inspectGitHubUrl);
    el("btn-gh-preview-tree").addEventListener("click", async () => {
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
    el("btn-gh-import").addEventListener("click", async () => {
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
    el("btn-gh-signin").addEventListener("click", async () => {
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
    el("btn-gh-signout").addEventListener("click", async () => {
      await apiFetch("/api/v1/intake/github/signout", { method: "POST" });
      await refreshGitHubAuthStatus();
    });
    el("input-gh-repo-filter").addEventListener("input", () => loadGitHubUserRepos());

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
    el("btn-ask-ollama")?.addEventListener("click", runOllamaSynthesis);
    el("btn-ask-save")?.addEventListener("click", saveCurrentChat);
    el("btn-chat-new")?.addEventListener("click", () => {
      state.activeChatId = null;
      state.askTurns = [];
      renderAskThread();
      el("ask-answer-area").classList.add("hidden");
      el("ask-empty-state").classList.remove("hidden");
      refreshSavedChatsList();
    });
    el("btn-ask-clear")?.addEventListener("click", () => {
      state.askTurns = [];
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
      el("docs-type-select").value = "file_block";
      el("docs-target-input").value = state.currentSource.file;
      switchWorkspaceTab("docs");
      el("btn-docs-generate")?.click();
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
