/* Studio Workbenches: Documentation Explorer, Documentation Generator, Intelligent Code Search, Local AI Engine (DOM API only). */
(() => {
  "use strict";

  const el = (id) => document.getElementById(id);
  const clear = (node) => {
    while (node && node.firstChild) node.removeChild(node.firstChild);
  };
  const make = (tag, opts = {}) => {
    const n = document.createElement(tag);
    if (opts.cls) n.className = opts.cls;
    if (opts.text !== undefined && opts.text !== null) n.textContent = String(opts.text);
    if (opts.type) n.type = opts.type;
    if (opts.title) n.title = String(opts.title);
    return n;
  };

  function app() {
    return window.RepoLensApp;
  }

  function toast(msg) {
    app()?.showToast(msg);
  }

  // -------------------------------------------------------------------------
  // 1. IN-APP DOCUMENTATION EXPLORER
  // -------------------------------------------------------------------------
  const wikiState = {
    catalog: null,
    currentPage: "overview.md",
    currentMarkdown: "",
    topoMode: false,
    staleMap: new Map(),
  };

  async function loadWikiCatalog() {
    const pid = app()?.getProjectId();
    if (!pid) return;
    const modBox = el("wiki-module-list");
    const body = el("wiki-page-body");
    if (modBox) {
      clear(modBox);
      modBox.appendChild(make("p", { cls: "small-note", text: "Loading documentation index…" }));
    }
    if (body) {
      clear(body);
      body.appendChild(make("p", { cls: "small-note", text: "Loading repository documentation…" }));
    }

    const excl = el("chk-wiki-excl-noise")?.checked !== false;
    try {
      const cat = await app().apiFetch(
        `/api/v1/projects/${encodeURIComponent(pid)}/wiki/tree?exclude_noise=${excl ? "true" : "false"}`
      );
      wikiState.catalog = cat;
      renderWikiSidebar();
      await openWikiPage(wikiState.currentPage || "overview.md");

      // Refresh stale documentation badges asynchronously without blocking reader render
      app()
        .apiFetch(`/api/v1/projects/${encodeURIComponent(pid)}/diff?exclude_noise=${excl ? "true" : "false"}`)
        .then((diff) => {
          wikiState.staleMap = new Map((diff.stale_pages || []).map((sp) => [sp.page, sp.reason]));
          const staleBar = el("wiki-stale-banner");
          if (staleBar) {
            clear(staleBar);
            if (wikiState.staleMap.size) {
              staleBar.appendChild(
                make("span", { cls: "pill pill-warn", text: `${wikiState.staleMap.size} outdated page(s) vs disk` })
              );
            }
          }
          renderWikiSidebar();
        })
        .catch(() => null);
    } catch (err) {
      if (body) {
        clear(body);
        body.appendChild(make("div", { cls: "inline-error", text: err.message || "Failed to load documentation index." }));
      }
    }
  }

  function renderWikiSidebar() {
    const box = el("wiki-module-list");
    if (!box || !wikiState.catalog) return;
    clear(box);
    const q = (el("wiki-nav-filter")?.value || "").trim().toLowerCase();

    let items = (wikiState.catalog.nodes || []).slice();
    if (wikiState.topoMode) {
      items.sort((a, b) => (a.topo_rank || 0) - (b.topo_rank || 0));
    }

    for (const nd of items) {
      const label = nd.is_overview ? "Overview" : nd.title;
      if (q && !label.toLowerCase().includes(q) && !nd.page.toLowerCase().includes(q)) continue;
      const b = make("button", {
        cls: nd.page === wikiState.currentPage ? "nav-item-btn active" : "nav-item-btn",
        type: "button",
        title: `${nd.files_count} file(s) · ${nd.loc_code} LOC`,
      });
      const indent = !wikiState.topoMode && nd.depth > 0 ? "  ".repeat(nd.depth) + "↳ " : "";
      b.appendChild(make("span", { text: `${indent}${label}` }));
      const right = make("span", { cls: "btn-row" });
      if (wikiState.staleMap.has(nd.page)) {
        right.appendChild(make("span", { cls: "pill pill-warn", text: "stale", title: wikiState.staleMap.get(nd.page) }));
      }
      right.appendChild(make("span", { cls: "small-note", text: String(nd.files_count) }));
      b.appendChild(right);
      b.addEventListener("click", () => openWikiPage(nd.page));
      box.appendChild(b);
    }
  }

  async function openWikiPage(pageName) {
    const pid = app()?.getProjectId();
    if (!pid) return;
    wikiState.currentPage = pageName || "overview.md";
    renderWikiSidebar();

    const body = el("wiki-page-body");
    const meta = el("wiki-meta-bar");
    const svgsBox = el("wiki-page-svgs");
    const tocList = el("wiki-toc-list");
    const refsList = el("wiki-source-refs");
    const pager = el("wiki-pager");
    if (!body) return;
    clear(body);
    body.appendChild(make("p", { cls: "small-note", text: `Loading ${wikiState.currentPage}…` }));

    const excl = el("chk-wiki-excl-noise")?.checked !== false;
    let data;
    try {
      data = await app().apiFetch(
        `/api/v1/projects/${encodeURIComponent(pid)}/wiki/page?page=${encodeURIComponent(wikiState.currentPage)}&exclude_noise=${excl ? "true" : "false"}`
      );
    } catch (err) {
      clear(body);
      body.appendChild(make("div", { cls: "inline-error", text: err.message || "Failed to load Wiki page." }));
      return;
    }
    wikiState.currentPage = data.page;
    wikiState.currentMarkdown = data.markdown || "";

    if (meta) {
      clear(meta);
      meta.appendChild(make("span", { cls: "pill pill-info", text: data.title }));
      if (data.topo_order_index) {
        meta.appendChild(make("span", { cls: "pill pill-muted", text: `Dependency Order #${data.topo_order_index}` }));
      }
      if ((data.depends_on || []).length) {
        meta.appendChild(make("span", { cls: "pill pill-muted", text: `Depends on ${data.depends_on.length}` }));
      }
      if ((data.depended_by || []).length) {
        meta.appendChild(make("span", { cls: "pill pill-safe", text: `Used by ${data.depended_by.length}` }));
      }
      if (wikiState.staleMap.has(data.page)) {
        meta.appendChild(make("span", { cls: "pill pill-warn", text: `Outdated: ${wikiState.staleMap.get(data.page)}` }));
      }
    }

    app().renderMarkdownToElement(body, wikiState.currentMarkdown, {
      onOpenSource: app().openSource,
      onOpenWikiPage: (pg) => openWikiPage(pg),
    });

    if (svgsBox) {
      clear(svgsBox);
      for (const [key, svgRaw] of Object.entries(data.svgs || {})) {
        if (!svgRaw) continue;
        const sdoc = new DOMParser().parseFromString(svgRaw, "image/svg+xml");
        if (sdoc.documentElement && sdoc.documentElement.tagName.toLowerCase() === "svg") {
          const card = make("div", { cls: "graph-canvas" });
          const imported = document.importNode(sdoc.documentElement, true);
          card.appendChild(imported);
          svgsBox.appendChild(card);
        }
        void key;
      }
    }

    if (tocList) {
      clear(tocList);
      for (const h of data.toc || []) {
        const tb = make("button", {
          cls: h.level >= 3 ? "toc-link-btn lvl-3" : "toc-link-btn",
          type: "button",
          text: h.title,
        });
        tb.addEventListener("click", () => {
          const anchor = body.querySelector(`[id="${CSS.escape(h.anchor)}"]`);
          if (anchor) anchor.scrollIntoView({ behavior: "smooth", block: "start" });
        });
        tocList.appendChild(tb);
      }
    }

    if (refsList) {
      clear(refsList);
      for (const sr of (data.source_refs || []).slice(0, 20)) {
        const sb = make("button", { cls: "nav-item-btn", type: "button", text: sr.label || sr.file });
        sb.addEventListener("click", () =>
          app().openSource(sr.file, sr.start_line || 1, sr.end_line || 100, sr.start_line, sr.end_line)
        );
        refsList.appendChild(sb);
      }
    }

    if (pager) {
      clear(pager);
      if (data.prev_page) {
        const prev = make("button", { cls: "btn-secondary", type: "button", text: `← ${data.prev_page}` });
        prev.addEventListener("click", () => openWikiPage(data.prev_page));
        pager.appendChild(prev);
      } else {
        pager.appendChild(make("span"));
      }
      if (data.next_page) {
        const next = make("button", { cls: "btn-secondary", type: "button", text: `${data.next_page} →` });
        next.addEventListener("click", () => openWikiPage(data.next_page));
        pager.appendChild(next);
      }
    }
  }

  // -------------------------------------------------------------------------
  // 2. DOCUMENTATION GENERATOR WORKBENCH
  // -------------------------------------------------------------------------
  const docsState = { markdown: "", title: "repolens-doc.md" };

  async function runDocsGenerator(polishWithLlm = false) {
    const pid = app()?.getProjectId();
    if (!pid) return;
    const prevBox = el("docs-preview-body");
    const extraBox = el("docs-extra-box");
    clear(prevBox);
    if (extraBox) clear(extraBox);
    prevBox.appendChild(make("p", { cls: "small-note", text: polishWithLlm ? "Generating & polishing with local Ollama…" : "Generating deterministic documentation…" }));

    try {
      const docType = el("docs-type-select")?.value || "readme";
      let target = (el("docs-target-input")?.value || "").trim();
      if (!target && (docType === "file_block" || docType === "module")) {
        const src = app().getCurrentSource();
        if (src && src.file) {
          target = docType === "module" && src.file.includes("/") ? src.file.split("/").slice(0, 2).join("/") : src.file;
        } else {
          const files = app().getTreeFiles() || [];
          if (files.length) target = files[0].path;
        }
        if (el("docs-target-input")) el("docs-target-input").value = target;
      }

      const res = await app().apiFetch(`/api/v1/projects/${encodeURIComponent(pid)}/docs/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          doc_type: docType,
          target: target || ".",
          include_diagrams: el("docs-include-diagrams")?.checked !== false,
          exclude_noise: el("docs-excl-noise")?.checked !== false,
          staged: Boolean(el("docs-staged-diff")?.checked),
          polish_with_llm: polishWithLlm,
        }),
      });

      const finalMd = (res.llm_polish && res.llm_polish.text) || res.markdown || "";
      docsState.markdown = finalMd;
      docsState.title = `${(res.doc_type || "doc")}.md`;
      app().renderMarkdownToElement(prevBox, finalMd, { onOpenSource: app().openSource });

      if (extraBox && res.extra) {
        if (res.extra.copyable_comment_header) {
          const card = make("div", { cls: "learn-card" });
          const ch = make("div", { cls: "card-head" });
          ch.appendChild(make("strong", { text: "Copyable Non-Destructive Source Header Block" }));
          const cpBtn = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Copy Header" });
          cpBtn.addEventListener("click", () => {
            if (navigator.clipboard) {
              navigator.clipboard.writeText(res.extra.copyable_comment_header);
              toast("Copied comment block header");
            }
          });
          ch.appendChild(cpBtn);
          card.appendChild(ch);
          card.appendChild(make("pre", { cls: "code-pre", text: res.extra.copyable_comment_header }));
          extraBox.appendChild(card);
        }
        if (res.extra.commit_message) {
          const card = make("div", { cls: "learn-card" });
          const ch = make("div", { cls: "card-head" });
          ch.appendChild(make("strong", { text: `Conventional Commit Proposal: ${res.extra.commit_message}` }));
          const cpBtn = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Copy Commit Message" });
          cpBtn.addEventListener("click", () => {
            if (navigator.clipboard) {
              navigator.clipboard.writeText(res.extra.commit_message);
              toast("Copied commit message");
            }
          });
          ch.appendChild(cpBtn);
          card.appendChild(ch);
          extraBox.appendChild(card);
        }
      }
      if (res.llm_polish && extraBox) {
        const note = make("div", { cls: "summary-banner", text: `Polished by ${res.llm_polish.model} (${res.llm_polish.eval_count || 0} tok · ${res.llm_polish.tokens_per_sec || "?"} tok/s) — ${res.llm_polish.disclaimer}` });
        extraBox.appendChild(note);
      }
    } catch (err) {
      clear(prevBox);
      prevBox.appendChild(make("div", { cls: "inline-error", text: err.message }));
    }
  }

  // -------------------------------------------------------------------------
  // 3. INTELLIGENT CODE SEARCH & QUALITY EVALUATOR
  // -------------------------------------------------------------------------
  async function runHybridRagSearch() {
    const pid = app()?.getProjectId();
    const q = (el("rag-query-input")?.value || "").trim();
    if (!pid || !q) return;
    const out = el("rag-results-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Executing hybrid filtered retrieval…" }));

    const lang = el("rag-filter-lang")?.value || "";
    const res = await app().apiFetch(`/api/v1/projects/${encodeURIComponent(pid)}/search/hybrid`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: q,
        system: el("rag-system-select")?.value || "hybrid",
        top_k: 15,
        filters: {
          languages: lang ? [lang] : [],
          path_prefix: el("rag-filter-prefix")?.value || "",
          kind: el("rag-filter-kind")?.value || "",
          exclude_tests: Boolean(el("rag-excl-tests")?.checked),
          exclude_noise: Boolean(el("rag-excl-noise")?.checked),
        },
      }),
    });

    clear(out);
    const metaCard = make("div", { cls: "summary-banner" });
    metaCard.textContent = `System: ${res.system_used} · Returned ${res.returned} of ${res.total_unfiltered} candidate(s) in ${res.latency_ms} ms${res.dense_enabled ? " · Dense Active" : ""}`;
    out.appendChild(metaCard);

    if (!(res.hits || []).length) {
      out.appendChild(make("div", { cls: "learn-card", text: "No symbols matched query + active metadata filters." }));
      return;
    }

    for (const h of res.hits) {
      const card = make("div", { cls: "learn-card" });
      const head = make("div", { cls: "card-head" });
      const left = make("div");
      const btn = make("button", { cls: "btn-link", type: "button", text: `#${h.rank} ${h.qualified_name}` });
      btn.addEventListener("click", () =>
        app().openSource(h.file, Math.max(1, (h.start_line || 1) - 4), (h.end_line || 1) + 14, h.start_line, h.end_line)
      );
      left.append(btn, make("span", { cls: "small-note", text: `  ${h.file}:${h.start_line}-${h.end_line}` }));
      head.append(left, make("span", { cls: "pill pill-info", text: `score ${h.score}` }));
      card.appendChild(head);

      // Retrieval Inspector score & term attribution
      const ex = h.match_explain || {};
      const bar = make("div", { cls: "rag-score-bar-row" });
      bar.appendChild(make("span", { cls: "pill pill-muted", text: h.language }));
      if (ex.b0_exact_score > 0) bar.appendChild(make("span", { cls: "pill pill-safe", text: `Exact: ${ex.b0_exact_score}` }));
      if (ex.b2_bm25f_score > 0) bar.appendChild(make("span", { cls: "pill pill-info", text: `BM25F: ${ex.b2_bm25f_score}` }));
      if (ex.b3_graph_score > 0) bar.appendChild(make("span", { cls: "pill pill-info", text: `1-Hop: ${ex.b3_graph_score}` }));
      if (ex.b4_ppr_score > 0) bar.appendChild(make("span", { cls: "pill pill-muted", text: `PPR: ${ex.b4_ppr_score}` }));
      if (ex.b5_dense_score !== null && ex.b5_dense_score !== undefined) {
        bar.appendChild(make("span", { cls: "pill pill-llm", text: `Dense: ${ex.b5_dense_score}` }));
      }
      if ((ex.matched_fields || []).length) {
        bar.appendChild(make("span", { cls: "small-note", text: `Fields: ${ex.matched_fields.join(", ")}` }));
      }
      if ((ex.matched_terms || []).length) {
        bar.appendChild(make("span", { cls: "small-note", text: `Terms: ${ex.matched_terms.join(", ")}` }));
      }
      card.appendChild(bar);

      if (h.body_excerpt) card.appendChild(make("pre", { cls: "code-pre", text: h.body_excerpt }));
      out.appendChild(card);
    }
  }

  async function runRetrievalBenchmark() {
    const pid = app()?.getProjectId();
    if (!pid) return;
    const out = el("rag-eval-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Evaluating search ranking strategies on repository-grounded queries…" }));
    const ev = await app().apiFetch(`/api/v1/projects/${encodeURIComponent(pid)}/retrieval/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ top_k: 5 }),
    });
    clear(out);
    const card = make("div", { cls: "learn-card" });
    card.appendChild(make("h4", { text: `Search Quality Evaluation (${ev.cases_count} repo queries, Top-${ev.top_k})` }));
    const wrap = make("div", { cls: "table-scroll" });
    const tbl = make("table", { cls: "data-table" });
    const thead = make("thead");
    const hr = make("tr");
    for (const c of ["System", `Hit@${ev.top_k}`, "MRR", "Latency (ms)"]) hr.appendChild(make("th", { text: c }));
    thead.appendChild(hr);
    tbl.appendChild(thead);
    const tbody = make("tbody");
    for (const s of ev.systems || []) {
      const tr = make("tr");
      tr.appendChild(make("td", { text: s.system }));
      tr.appendChild(make("td", { text: `${Math.round(s.hit_rate_at_k * 100)}%` }));
      tr.appendChild(make("td", { text: String(s.mrr) }));
      tr.appendChild(make("td", { text: `${s.latency_ms} ms` }));
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    wrap.appendChild(tbl);
    card.appendChild(wrap);
    out.appendChild(card);
  }

  // -------------------------------------------------------------------------
  // 4. LOCAL AI ENGINE, MODEL DETECTION & CONFIGURATION WORKBENCH
  // -------------------------------------------------------------------------
  async function renderModelsWorkbench(containerId) {
    const root = el(containerId);
    if (!root) return;
    clear(root);
    root.appendChild(make("p", { cls: "small-note", text: "Inspecting local engines, Ollama runtime & inference settings…" }));

    try {
      const st = await app().apiFetch("/api/v1/models/status");
      app().updateOperatingModeIndicator(st);
      clear(root);

      // 1. 3-Operating Mode Selector Cards
      const modeCard = make("div", { cls: "learn-card" });
      modeCard.appendChild(make("h3", { text: "Operating Mode (Zero-LLM by Default)" }));
      if (st.offline) {
        modeCard.appendChild(make("div", { cls: "inline-warn", text: "Server started with --offline: Local LLM & GitHub network calls are locked off." }));
      }
      const modeRow = make("div", { cls: "overview-cards" });
      for (const m of st.modes || []) {
        const mc = make("div", { cls: "stat-card" });
        const active = st.operating_mode === m.id;
        mc.appendChild(make("strong", { text: m.name }));
        mc.appendChild(make("p", { cls: "small-note", text: m.description }));
        const selBtn = make("button", {
          cls: active ? "btn-primary btn-compact" : "btn-secondary btn-compact",
          type: "button",
          text: active ? "Active Mode" : m.available ? "Activate" : "Locked (Offline)",
        });
        selBtn.disabled = active || !m.available;
        selBtn.addEventListener("click", async () => {
          const olModelInput = el("cfg-ollama-model")?.value || st.ollama?.selected_model || (st.ollama?.models || [])[0] || "";
          const updated = await app().apiFetch("/api/v1/models/config", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ operating_mode: m.id, ollama_model: olModelInput }),
          });
          app().updateOperatingModeIndicator(updated);
          toast(`Switched operating mode to ${m.name}`);
          await renderModelsWorkbench(containerId);
        });
        mc.appendChild(selBtn);
        modeRow.appendChild(mc);
      }
      modeCard.appendChild(modeRow);
      root.appendChild(modeCard);

      // 2. Local Model Configuration Card
      const ol = st.ollama || {};
      const olCard = make("div", { cls: "learn-card" });
      const olHead = make("div", { cls: "card-head" });
      olHead.appendChild(make("h3", { text: "Local Model Configuration" }));
      olHead.appendChild(
        make("span", {
          cls: ol.available ? "pill pill-safe" : "pill pill-muted",
          text: ol.available ? `Online · ${(ol.models || []).length} model(s)` : "Daemon not active / standby",
        })
      );
      olCard.appendChild(olHead);

      const probeRow = make("div", { cls: "card-controls" });
      const urlInp = make("input");
      urlInp.id = "cfg-ollama-url";
      urlInp.type = "text";
      urlInp.value = String(ol.base_url || "127.0.0.1:11434").replace(/^https?:\/\//i, "");
      urlInp.placeholder = "127.0.0.1:11434";

      const modelInp = make("input");
      modelInp.id = "cfg-ollama-model";
      modelInp.type = "text";
      modelInp.value = ol.selected_model || "";
      modelInp.placeholder = "Model tag (e.g. llama3.2, qwen2.5-coder:7b)";

      const probeBtn = make("button", { cls: "btn-secondary", type: "button", text: "Detect Available Models" });
      probeBtn.disabled = Boolean(st.offline);

      const testBtn = make("button", { cls: "btn-secondary", type: "button", text: "Model Connectivity Test" });
      testBtn.disabled = Boolean(st.offline);

      probeRow.append(urlInp, modelInp, probeBtn, testBtn);
      olCard.appendChild(probeRow);

      const probeOut = make("div", { cls: "learn-stack" });
      const renderDetectedModels = (details) => {
        clear(probeOut);
        if (!details || !details.length) return;
        const wrap = make("div", { cls: "table-scroll" });
        const tbl = make("table", { cls: "data-table" });
        const thead = make("thead");
        const hr = make("tr");
        for (const h of ["Model", "Params", "Quant", "Size", "Select"]) hr.appendChild(make("th", { text: h }));
        thead.appendChild(hr);
        tbl.appendChild(thead);
        const tb = make("tbody");
        for (const d of details) {
          const tr = make("tr");
          tr.appendChild(make("td", { text: d.name }));
          tr.appendChild(make("td", { text: d.parameter_size || "—" }));
          tr.appendChild(make("td", { text: d.quantization || "—" }));
          tr.appendChild(make("td", { text: d.size_mb ? `${d.size_mb} MB` : "—" }));
          const td = make("td");
          const useBtn = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Use Model" });
          useBtn.addEventListener("click", () => {
            modelInp.value = d.name;
            toast(`Selected ${d.name} — click Save Runtime Config or Activate Local LLM`);
          });
          td.appendChild(useBtn);
          tr.appendChild(td);
          tb.appendChild(tr);
        }
        tbl.appendChild(tb);
        wrap.appendChild(tbl);
        probeOut.appendChild(wrap);
      };
      renderDetectedModels(ol.models_detail || []);

      probeBtn.addEventListener("click", async () => {
        clear(probeOut);
        probeOut.appendChild(make("p", { cls: "small-note", text: "Probing Ollama /api/tags…" }));
        try {
          const pr = await app().apiFetch("/api/v1/models/probe", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ base_url: urlInp.value }),
          });
          if (!pr.available) {
            clear(probeOut);
            probeOut.appendChild(make("div", { cls: "inline-warn", text: `Ollama unreachable at ${pr.base_url}: ${pr.error || "connection refused"}. Start Ollama locally and try again.` }));
            return;
          }
          if (!(pr.models_detail || []).length) {
            clear(probeOut);
            probeOut.appendChild(make("p", { cls: "small-note", text: `Connected to ${pr.base_url}, but no models pulled yet (run e.g. 'ollama pull qwen2.5-coder:7b').` }));
            return;
          }
          renderDetectedModels(pr.models_detail);
        } catch (err) {
          clear(probeOut);
          probeOut.appendChild(make("div", { cls: "inline-error", text: err.message }));
        }
      });

      const testOut = make("div", { cls: "learn-stack" });
      testBtn.addEventListener("click", async () => {
        clear(testOut);
        testOut.appendChild(make("p", { cls: "small-note", text: "Running model connectivity test…" }));
        try {
          const tr = await app().apiFetch("/api/v1/models/test", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ base_url: urlInp.value, model: modelInp.value }),
          });
          clear(testOut);
          testOut.appendChild(
            make("div", {
              cls: "summary-banner",
              text: `${tr.model}: "${tr.text}" (${tr.duration_ms} ms · ${tr.tokens_per_sec || "?"} tok/s)`,
            })
          );
        } catch (err) {
          clear(testOut);
          testOut.appendChild(make("div", { cls: "inline-error", text: err.message }));
        }
      });

      // Runtime parameter controls
      const paramRow = make("div", { cls: "card-controls" });
      const tempInp = make("input");
      tempInp.type = "number";
      tempInp.step = "0.05";
      tempInp.min = "0";
      tempInp.max = "1.5";
      tempInp.value = String(ol.temperature ?? 0.2);

      const ctxInp = make("input");
      ctxInp.type = "number";
      ctxInp.step = "512";
      ctxInp.min = "1024";
      ctxInp.max = "32768";
      ctxInp.value = String(ol.num_ctx ?? 4096);

      const maxTokInp = make("input");
      maxTokInp.type = "number";
      maxTokInp.step = "64";
      maxTokInp.min = "64";
      maxTokInp.max = "4096";
      maxTokInp.value = String(ol.max_tokens ?? 512);

      const presetSel = make("select");
      for (const [pk, pv] of Object.entries(st.prompt_presets || {})) {
        const opt = make("option", { text: pv.name });
        opt.value = pk;
        if (pk === ol.system_preset) opt.selected = true;
        presetSel.appendChild(opt);
      }

      const saveCfgBtn = make("button", { cls: "btn-primary", type: "button", text: "Save Runtime Config" });
      saveCfgBtn.addEventListener("click", async () => {
        const updated = await app().apiFetch("/api/v1/models/config", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            operating_mode: modelInp.value.trim() && !st.offline && st.operating_mode === "local_llm" ? "local_llm" : st.operating_mode,
            ollama_url: urlInp.value,
            ollama_model: modelInp.value,
            temperature: Number(tempInp.value),
            num_ctx: Number(ctxInp.value),
            max_tokens: Number(maxTokInp.value),
            system_preset: presetSel.value,
          }),
        });
        app().updateOperatingModeIndicator(updated);
        toast("Saved local model runtime parameters");
      });

      const mkLbl = (txt, inputEl) => {
        const l = make("label", { cls: "inline-select", text: txt });
        l.appendChild(inputEl);
        return l;
      };
      paramRow.append(mkLbl("Temp:", tempInp), mkLbl("Ctx:", ctxInp), mkLbl("MaxTok:", maxTokInp), mkLbl("Template:", presetSel), saveCfgBtn);
      olCard.append(paramRow, probeOut, testOut);
      root.appendChild(olCard);

      // 3. Deterministic Retrieval Systems & Embeddings Matrix
      const rCard = make("div", { cls: "learn-card" });
      rCard.appendChild(make("h3", { text: "Search Ranking Engines & Embeddings" }));
      const tbl = make("table", { cls: "data-table" });
      const thead = make("thead");
      const hr = make("tr");
      for (const c of ["ID", "Engine", "Status"]) hr.appendChild(make("th", { text: c }));
      thead.appendChild(hr);
      tbl.appendChild(thead);
      const tb = make("tbody");
      for (const s of st.retrieval_systems || []) {
        const tr = make("tr");
        tr.appendChild(make("td", { text: s.id }));
        tr.appendChild(make("td", { text: s.name }));
        const stTd = make("td");
        stTd.appendChild(
          make("span", {
            cls: s.available ? "pill pill-safe" : "pill pill-muted",
            text: s.available ? "Ready" : "Unavailable",
          })
        );
        if (!s.available && s.reason) {
          stTd.appendChild(document.createTextNode(" "));
          app().appendFormattedInline(stTd, s.reason, null);
        }
        tr.appendChild(stTd);
        tb.appendChild(tr);
      }
      tbl.appendChild(tb);
      rCard.appendChild(tbl);
      root.appendChild(rCard);
    } catch (err) {
      clear(root);
      root.appendChild(make("div", { cls: "inline-error", text: err.message }));
    }
  }

  // -------------------------------------------------------------------------
  // Event Listeners
  // -------------------------------------------------------------------------
  window.addEventListener("DOMContentLoaded", () => {
    document.addEventListener("repolens:tab-activated", (ev) => {
      const t = ev.detail && ev.detail.tab;
      if (t === "wiki") loadWikiCatalog().catch((e) => toast(e.message));
      if (t === "models") renderModelsWorkbench("models-workbench-root");
    });
    document.addEventListener("repolens:load-models-modal", () => renderModelsWorkbench("models-modal-body"));
    document.addEventListener("repolens:open-wiki-page", (ev) => {
      if (ev.detail && ev.detail.page) openWikiPage(ev.detail.page);
    });

    el("btn-wiki-refresh")?.addEventListener("click", () => loadWikiCatalog().catch((e) => toast(e.message)));
    el("chk-wiki-excl-noise")?.addEventListener("change", () => loadWikiCatalog().catch(() => null));
    el("wiki-nav-filter")?.addEventListener("input", renderWikiSidebar);
    el("btn-wiki-toggle-order")?.addEventListener("click", () => {
      wikiState.topoMode = !wikiState.topoMode;
      el("btn-wiki-toggle-order").textContent = wikiState.topoMode ? "Order: Dependency-Based Ordering" : "Order: Documentation Structure";
      renderWikiSidebar();
    });
    el("btn-wiki-copy-md")?.addEventListener("click", () => {
      if (wikiState.currentMarkdown && navigator.clipboard) {
        navigator.clipboard.writeText(wikiState.currentMarkdown);
        toast(`Copied ${wikiState.currentPage}`);
      }
    });
    el("btn-wiki-download-html")?.addEventListener("click", () => {
      const pid = app()?.getProjectId();
      if (pid) window.location.href = `/api/v1/projects/${encodeURIComponent(pid)}/wiki/download?format=html`;
    });

    el("btn-docs-generate")?.addEventListener("click", () => runDocsGenerator(false));
    el("btn-docs-polish")?.addEventListener("click", () => runDocsGenerator(true));
    el("btn-docs-copy-md")?.addEventListener("click", () => {
      if (docsState.markdown && navigator.clipboard) {
        navigator.clipboard.writeText(docsState.markdown);
        toast("Copied generated Markdown");
      }
    });
    el("btn-docs-export-md")?.addEventListener("click", () => {
      if (docsState.markdown) app()?.downloadBlob(docsState.title || "doc.md", docsState.markdown, "text/markdown");
    });

    el("rag-search-form")?.addEventListener("submit", (ev) => {
      ev.preventDefault();
      runHybridRagSearch().catch((e) => toast(e.message));
    });
    el("btn-rag-eval")?.addEventListener("click", () => runRetrievalBenchmark().catch((e) => toast(e.message)));
  });
})();
