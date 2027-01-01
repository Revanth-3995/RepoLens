/* Studio Learning, Architecture, Improve, Impact, Diff, Practice, Interview & Design controller (DOM API only). */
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
  const fmtInline = (parent, text) => {
    if (window.RepoLensApp && window.RepoLensApp.appendFormattedInline) {
      window.RepoLensApp.appendFormattedInline(parent, text, window.RepoLensApp.openSource);
    } else {
      parent.textContent = String(text || "");
    }
  };

  const csrfMeta = document.querySelector('meta[name="repolens-csrf"]');
  let activeProjectId = null;
  const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") || "" : "";

  async function api(url, opts = {}) {
    const headers = Object.assign({}, opts.headers || {});
    if (opts.method && opts.method !== "GET" && csrfToken) {
      headers["X-RepoLens-CSRF"] = csrfToken;
    }
    const resp = await fetch(url, Object.assign({}, opts, { headers, credentials: "same-origin" }));
    if (!resp.ok) {
      const txt = await resp.text();
      throw new Error(`${resp.status}: ${txt}`);
    }
    return resp.json();
  }

  async function ensureProject() {
    if (window.RepoLensApp && window.RepoLensApp.getProjectId()) {
      activeProjectId = window.RepoLensApp.getProjectId();
      return activeProjectId;
    }
    const h = await api("/api/v1/health");
    if (h.active_project_id) activeProjectId = h.active_project_id;
    return activeProjectId;
  }

  function downloadFile(filename, content, mime) {
    if (window.RepoLensApp && window.RepoLensApp.downloadBlob) {
      window.RepoLensApp.downloadBlob(filename, content, mime);
      return;
    }
    const blob = new Blob([content], { type: mime || "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function toast(msg) {
    if (window.RepoLensApp && window.RepoLensApp.showToast) {
      window.RepoLensApp.showToast(msg);
    }
  }

  let cachedTreeFiles = [];
  let cachedTreeProject = "";
  let pendingReadFile = "";
  let pendingFileLesson = false;

  async function ensureReadSelectors(forcedFile = "") {
    const pid = await ensureProject();
    if (!pid) return;
    const folderSel = el("read-folder-select");
    const fileSel = el("read-file-select");
    if (!folderSel || !fileSel) return;
    if (cachedTreeProject !== pid) {
      const tree = await api(`/api/v1/projects/${encodeURIComponent(pid)}/tree`);
      cachedTreeFiles = (tree.files || []).map((f) => f.path);
      cachedTreeProject = pid;
      const dirs = new Set(["(all)", "(root)"]);
      for (const p of cachedTreeFiles) {
        const idx = p.lastIndexOf("/");
        if (idx > 0) dirs.add(p.slice(0, idx));
      }
      clear(folderSel);
      for (const d of Array.from(dirs).sort()) {
        const opt = make("option", { text: d });
        opt.value = d;
        folderSel.appendChild(opt);
      }
    }
    const targetFile = forcedFile || pendingReadFile;
    if (targetFile) {
      const idx = targetFile.lastIndexOf("/");
      folderSel.value = idx > 0 ? targetFile.slice(0, idx) : "(root)";
    }
    const chosenDir = folderSel.value || "(all)";
    const filtered = cachedTreeFiles.filter((p) => {
      if (chosenDir === "(all)") return true;
      if (chosenDir === "(root)") return !p.includes("/");
      return p.startsWith(chosenDir + "/");
    });
    const prevFile = targetFile || fileSel.value;
    clear(fileSel);
    for (const p of filtered) {
      const opt = make("option", { text: p });
      opt.value = p;
      fileSel.appendChild(opt);
    }
    if (prevFile && filtered.includes(prevFile)) fileSel.value = prevFile;
    else if (filtered.length) fileSel.value = filtered[0];
    pendingReadFile = "";
    if (el("read-file-input")) el("read-file-input").value = fileSel.value || "";
  }

  function renderSourceBadge(status) {
    return make("span", {
      cls: "pill pill-info",
      text: status === "reviewed" ? "verified" : "static-analysis",
    });
  }

  function openInReadTab(filePath, startLine = 1, endLine = 40) {
    pendingReadFile = filePath;
    if (el("read-file-input")) el("read-file-input").value = filePath;
    if (el("read-start-line")) el("read-start-line").value = String(Math.max(1, startLine));
    if (el("read-end-line")) el("read-end-line").value = String(Math.max(startLine, Math.min(endLine, startLine + 40)));
    if (window.RepoLensApp?.switchWorkspaceTab) {
      window.RepoLensApp.switchWorkspaceTab("read");
    } else {
      document.querySelector("button.tab-btn[data-tab='read']")?.click();
    }
  }

  // -------------------------------------------------------------------------
  // LEARN TAB (Guided Path + Progress Export / Import / Reset)
  // -------------------------------------------------------------------------
  async function loadLearnOverview() {
    const pid = await ensureProject();
    if (!pid) return;
    const gp = el("learn-guided-path");
    clear(gp);
    gp.appendChild(make("p", { cls: "small-note", text: "Loading guided learning path…" }));
    const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/overview`);
    const sum = el("learn-progress-summary");
    clear(sum);
    const prog = data.progress || {};
    for (const [lbl, val] of [
      ["Studied", (prog.studied_items || []).length],
      ["Quiz Attempts", (prog.quiz_progress || []).length],
      ["Reading Time", `~${data.guided_path?.total_estimated_minutes || 1} min`],
    ]) {
      const card = make("div", { cls: "stat-card" });
      card.appendChild(make("div", { cls: "stat-val", text: String(val) }));
      card.appendChild(make("div", { cls: "stat-lbl", text: lbl }));
      sum.appendChild(card);
    }

    clear(gp);
    for (const step of data.guided_path?.steps || []) {
      const card = make("div", { cls: "learn-card" });
      const head = make("div", { cls: "card-head" });
      head.appendChild(make("strong", { text: `${step.order}. ${step.qualified_name || step.name || "Symbol"}` }));
      const badges = make("div", { cls: "btn-row" });
      badges.appendChild(make("span", { cls: "pill pill-info", text: step.layer || "Core" }));
      if (step.is_entry_point) badges.appendChild(make("span", { cls: "pill pill-safe", text: "Entry point" }));
      head.appendChild(badges);
      card.appendChild(head);

      card.appendChild(
        make("p", {
          cls: "small-note",
          text: `${step.file || ""}:${step.start_line || 1}-${step.end_line || 1} · ${step.loc_code || 0} LOC · ~${step.estimated_minutes || 1} min`,
        })
      );
      if (step.checkpoints && step.checkpoints.length) {
        const ul = make("ul", { cls: "stmt-list" });
        for (const cp of step.checkpoints) {
          const li = make("li");
          fmtInline(li, cp);
          ul.appendChild(li);
        }
        card.appendChild(ul);
      }
      const btnRow = make("div", { cls: "btn-row" });
      if (step.file) {
        const readBtn = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Read lines" });
        readBtn.addEventListener("click", () => openInReadTab(step.file, step.start_line || 1, step.end_line || 40));
        btnRow.appendChild(readBtn);
      }
      if (step.qualified_name) {
        const fnBtn = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "11-section lesson" });
        fnBtn.addEventListener("click", () => {
          if (el("lesson-symbol-input")) el("lesson-symbol-input").value = step.qualified_name;
          window.RepoLensApp?.switchWorkspaceTab("read");
          loadSymbolLesson("function", step.qualified_name);
        });
        btnRow.appendChild(fnBtn);
      }
      card.appendChild(btnRow);
      gp.appendChild(card);
    }
  }

  // -------------------------------------------------------------------------
  // READ TAB (Lines + File/Function/Class Deep Lessons)
  // -------------------------------------------------------------------------
  async function loadReadLines() {
    const pid = await ensureProject();
    if (!pid) return;
    await ensureReadSelectors();
    const file = (el("read-file-select")?.value || el("read-file-input")?.value || "").trim();
    if (!file) return;
    if (el("read-file-input")) el("read-file-input").value = file;
    const s = Math.max(1, Number(el("read-start-line")?.value || 1));
    const e = Math.max(s, Number(el("read-end-line")?.value || s + 40));
    const predictFirst = Boolean(el("chk-predict-first")?.checked);
    const out = el("read-output");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: `Explaining blocks in ${file} (L${s}-L${e})…` }));

    const data = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/learn/lines?file=${encodeURIComponent(file)}&start_line=${s}&end_line=${e}`
    );
    clear(out);
    const head = make("div", { cls: "learn-card" });
    head.appendChild(make("strong", { text: `${data.file} (L${data.start_line}-L${data.end_line}) ` }));
    head.appendChild(renderSourceBadge(data.template_status));
    out.appendChild(head);

    const blocks = data.blocks || [];
    if (blocks.length) {
      for (const blk of blocks) {
        const card = make("div", { cls: "learn-card" });
        card.appendChild(make("h4", { text: blk.title || `Block L${blk.start_line}-${blk.end_line}` }));
        card.appendChild(make("pre", { cls: "code-pre", text: blk.code || "" }));
        const sumP = make("p", { cls: predictFirst ? "hidden" : "" });
        fmtInline(sumP, blk.summary || "");
        card.appendChild(sumP);
        if (predictFirst) {
          const rev = make("button", { cls: "btn-secondary", type: "button", text: "Reveal block explanation" });
          rev.addEventListener("click", () => {
            sumP.classList.remove("hidden");
            rev.remove();
          });
          card.appendChild(rev);
        }
        if (blk.lines && blk.lines.length) {
          const det = make("details", { cls: "sub-box" });
          det.appendChild(make("summary", { cls: "small-note", text: `Line-by-line breakdown (${blk.lines.length} lines)` }));
          const ul = make("ul", { cls: "stmt-list" });
          for (const it of blk.lines) {
            const li = make("li");
            fmtInline(li, `L${it.line}: ${it.narration}`);
            ul.appendChild(li);
          }
          det.appendChild(ul);
          card.appendChild(det);
        }
        out.appendChild(card);
      }
      return;
    }

    for (const item of data.lines || []) {
      if (item.is_blank) continue;
      const row = make("div", { cls: "learn-card" });
      row.appendChild(make("code", { text: `L${item.line}: ${item.source_line}` }));
      const nar = make("p", { cls: predictFirst ? "hidden" : "", text: `${item.narration}` });
      row.appendChild(nar);
      if (predictFirst) {
        const rev = make("button", { cls: "btn-secondary", type: "button", text: "Reveal narration" });
        rev.addEventListener("click", () => {
          nar.classList.remove("hidden");
          rev.remove();
        });
        row.appendChild(rev);
      }
      out.appendChild(row);
    }
  }

  async function loadFileLesson() {
    const pid = await ensureProject();
    if (!pid) return;
    await ensureReadSelectors();
    const file = (el("read-file-select")?.value || el("read-file-input")?.value || "").trim();
    if (!file) return;
    const out = el("read-output");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: `Loading file lesson for ${file}…` }));
    const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/file?target=${encodeURIComponent(file)}`);
    clear(out);
    const head = make("div", { cls: "learn-card" });
    head.appendChild(make("h4", { text: `File Lesson: ${data.file} (${data.language})` }));
    head.appendChild(make("p", { cls: "small-note", text: `Parse status: ${data.parse_status}` }));
    for (const r of data.roles || []) {
      const p = make("p");
      fmtInline(p, `Role \`${r.role}\`: ${r.evidence}`);
      head.appendChild(p);
    }
    if (data.leading_documentation) head.appendChild(make("pre", { cls: "code-pre", text: data.leading_documentation }));
    out.appendChild(head);

    if ((data.symbols || []).length) {
      const sc = make("div", { cls: "learn-card" });
      sc.appendChild(make("strong", { text: `Symbols (${data.symbols.length})` }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const s of data.symbols.slice(0, 30)) {
        const li = make("li");
        const b = make("button", { cls: "btn-link", type: "button", text: s.summary || s.qualified_name });
        b.addEventListener("click", () => loadSymbolLesson(s.kind === "class" ? "class" : "function", s.qualified_name));
        li.appendChild(b);
        ul.appendChild(li);
      }
      sc.appendChild(ul);
      out.appendChild(sc);
    }
  }

  async function loadSymbolLesson(kind, explicitTarget) {
    const pid = await ensureProject();
    if (!pid) return;
    const tgt = (explicitTarget || el("lesson-symbol-input")?.value || "").trim();
    if (!tgt) return;
    const out = el("read-output");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: `Loading ${kind} lesson for ${tgt}…` }));
    const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/${kind}?target=${encodeURIComponent(tgt)}`);
    clear(out);
    const card = make("div", { cls: "learn-card" });
    card.appendChild(make("h4", { text: `${kind === "class" ? "Class" : "11-Section Function"} Lesson: ${data.qualified_name || data.name || tgt}` }));
    if (data.file) card.appendChild(make("p", { cls: "small-note", text: `${data.file}:${data.start_line || 1}-${data.end_line || 1}` }));
    if (Array.isArray(data.sections)) {
      for (const sec of data.sections) {
        const box = make("div", { cls: "sub-box" });
        box.appendChild(make("strong", { text: sec.title || sec.heading || "Section" }));
        if (sec.body) {
          const p = make("p");
          fmtInline(p, sec.body);
          box.appendChild(p);
        }
        if (Array.isArray(sec.items)) {
          const ul = make("ul", { cls: "stmt-list" });
          for (const it of sec.items) {
            const li = make("li");
            fmtInline(li, typeof it === "string" ? it : JSON.stringify(it));
            ul.appendChild(li);
          }
          box.appendChild(ul);
        }
        card.appendChild(box);
      }
    } else {
      card.appendChild(make("pre", { cls: "code-pre", text: JSON.stringify(data, null, 2) }));
    }
    out.appendChild(card);
  }

  // -------------------------------------------------------------------------
  // ARCHITECTURE TAB (Layered SVG + Flows + Artifacts + Lightbox)
  // -------------------------------------------------------------------------
  function renderLayerDrilldown(arch, selectedLayer = "") {
    const box = el("arch-drilldown");
    if (!box) return;
    clear(box);
    const layersMap = arch.layers?.layers || {};
    const pretty = {
      presentation_api: "Presentation & API",
      business_logic: "Business Logic",
      data_access: "Data Access & Storage",
      infrastructure_config: "Infrastructure & Config",
      utilities: "Utilities & Helpers",
      tests: "Test Suite",
      other: "Docs & Scripts",
    };

    const btnRow = make("div", { cls: "btn-row" });
    for (const lyr of Object.keys(layersMap)) {
      const b = make("button", {
        cls: lyr === selectedLayer ? "btn-primary" : "btn-secondary",
        type: "button",
        text: `${pretty[lyr] || lyr} (${layersMap[lyr].length})`,
      });
      b.addEventListener("click", () => renderLayerDrilldown(arch, lyr));
      btnRow.appendChild(b);
    }
    box.appendChild(btnRow);

    if (!selectedLayer || !layersMap[selectedLayer]) {
      box.appendChild(make("p", { cls: "small-note", text: "Click any layer box or pill above to inspect folders and jump to source." }));
      return;
    }

    const files = layersMap[selectedLayer];
    const byDir = {};
    for (const f of files) {
      const d = f.includes("/") ? f.slice(0, f.lastIndexOf("/")) : "(root)";
      (byDir[d] = byDir[d] || []).push(f);
    }
    for (const d of Object.keys(byDir).sort()) {
      const card = make("div", { cls: "learn-card" });
      card.appendChild(make("strong", { text: `Folder: ${d} (${byDir[d].length} files)` }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const f of byDir[d].slice(0, 20)) {
        const li = make("li");
        const fb = make("button", { cls: "btn-link", type: "button", text: f });
        fb.addEventListener("click", () => window.RepoLensApp?.openSource(f, null, null));
        li.appendChild(fb);
        ul.appendChild(li);
      }
      card.appendChild(ul);
      box.appendChild(card);
    }
  }

  async function loadArchitecture() {
    const pid = await ensureProject();
    if (!pid) return;
    const sum = el("arch-summary");
    clear(sum);
    sum.appendChild(make("p", { cls: "small-note", text: "Loading architecture, request flows & artifacts…" }));
    const kind = el("arch-diagram-kind")?.value || "layers";
    const excl = el("chk-arch-excl-noise")?.checked !== false;
    const qExcl = excl ? "true" : "false";
    const [arch, diag, arts] = await Promise.all([
      api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/architecture?exclude_noise=${qExcl}`),
      api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/diagram?kind=${encodeURIComponent(kind)}&exclude_noise=${qExcl}`),
      api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/artifacts`).catch(() => ({ artifacts: [] })),
    ]);

    clear(sum);
    const card = make("div", { cls: "learn-card" });
    const fws = (arch.technology_profile?.detected_libraries || []).map((f) => `${f.name} (${f.category})`).join(", ");
    card.appendChild(make("p", { text: `Detected stack: ${fws || "standard library"}` }));
    const artList = (arts.artifacts || []).filter((a) => !excl || !/(^|\/)(corpus|tests\/fixtures|\.repolens)/.test(a.path));
    card.appendChild(make("p", { text: `Request flows traced: ${(arch.request_flows?.flows || []).length} · Build/CI artifacts: ${artList.length}` }));
    const obs = arch.layers?.observations || [];
    if (obs.length) {
      const det = make("details", { cls: "sub-box" });
      det.appendChild(make("summary", { cls: "small-note", text: `Cross-layer dependency observations (${obs.length})` }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const o of obs) {
        const li = make("li");
        fmtInline(li, o.observation);
        ul.appendChild(li);
      }
      det.appendChild(ul);
      card.appendChild(det);
    }
    sum.appendChild(card);

    const svgBox = el("arch-diagram-svg");
    clear(svgBox);
    if (diag.svg) {
      const doc = new DOMParser().parseFromString(diag.svg, "image/svg+xml");
      if (doc.documentElement && doc.documentElement.tagName.toLowerCase() === "svg") {
        const imported = document.importNode(doc.documentElement, true);
        for (const g of imported.querySelectorAll("g.arch-cluster")) {
          g.addEventListener("click", () => {
            const lyr = g.getAttribute("data-node-id") || "";
            renderLayerDrilldown(arch, lyr);
          });
        }
        svgBox.appendChild(imported);
      }
    }
    renderLayerDrilldown(arch, "");
    const mmd = el("arch-diagram-mermaid");
    if (mmd) mmd.textContent = diag.mermaid || "";

    const flBox = el("arch-flows-list");
    if (flBox) {
      clear(flBox);
      const flows = arch.request_flows?.flows || [];
      if (flows.length) {
        const fc = make("div", { cls: "learn-card" });
        fc.appendChild(make("h4", { text: `Traced Request & CLI Flows (${flows.length})` }));
        for (const fl of flows.slice(0, 12)) {
          const det = make("details", { cls: "sub-box" });
          det.appendChild(make("summary", { text: `${fl.route} — ${fl.handler} (${fl.file}:${fl.line})` }));
          const ul = make("ul", { cls: "stmt-list" });
          for (const st of fl.steps || []) {
            const sfx = (st.side_effects || []).length ? ` [side-effects: ${st.side_effects.join(", ")}]` : "";
            ul.appendChild(make("li", { text: `depth ${st.depth}: ${st.qualified_name} (${st.file}:${st.start_line})${sfx}` }));
          }
          det.appendChild(ul);
          fc.appendChild(det);
        }
        flBox.appendChild(fc);
      }
    }

    const artBox = el("arch-artifacts-box");
    if (artBox) {
      clear(artBox);
      if (artList.length) {
        const ac = make("div", { cls: "learn-card" });
        ac.appendChild(make("h4", { text: `Build, CI, Container & Manifest Artifacts (${artList.length})` }));
        const wrap = make("div", { cls: "table-scroll" });
        const tbl = make("table", { cls: "data-table" });
        const thead = make("thead");
        const hr = make("tr");
        for (const col of ["Artifact", "Category", "Units", "Linked Source Files"]) hr.appendChild(make("th", { text: col }));
        thead.appendChild(hr);
        tbl.appendChild(thead);
        const tbody = make("tbody");
        for (const a of artList.slice(0, 30)) {
          const tr = make("tr");
          const pTd = make("td");
          const pb = make("button", { cls: "btn-link", type: "button", text: a.path });
          pb.addEventListener("click", () => window.RepoLensApp?.openSource(a.path, null, null));
          pTd.appendChild(pb);
          tr.appendChild(pTd);
          tr.appendChild(make("td", { text: a.category }));
          tr.appendChild(make("td", { text: (a.units || []).map((u) => u.name).slice(0, 4).join(", ") || "—" }));
          tr.appendChild(make("td", { text: (a.linked_files || []).slice(0, 4).join(", ") || "—" }));
          tbody.appendChild(tr);
        }
        tbl.appendChild(tbody);
        wrap.appendChild(tbl);
        ac.appendChild(wrap);
        artBox.appendChild(ac);
      }
    }
  }

  // -------------------------------------------------------------------------
  // IMPROVE TAB (Accurate Checklist Counts, Search, Noise Exclusion, Paging)
  // -------------------------------------------------------------------------
  let lastFindingsReport = null;
  let improveShowLimit = 25;
  let findingsOffset = 0;
  let findingsRequest = 0;
  async function exportFindings() {
    const pid = await ensureProject();
    if (!pid) return [];
    const cat = el("improve-cat-filter")?.value || "";
    const sev = el("improve-sev-filter")?.value || "";
    const scope = el("chk-improve-excl-noise")?.checked === false ? "all" : "production";
    const q = (el("improve-search-filter")?.value || "").trim();
    const findings = [];
    for (let offset = 0; ; offset += 250) {
      const params = new URLSearchParams({ category: cat, severity: sev, scope, q, exclude_noise: String(scope === "production"), limit: "250", offset: String(offset) });
      const page = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/findings?${params}`);
      findings.push(...(page.findings || []));
      if (!page.pagination?.has_more) break;
    }
    return findings;
  }

  function renderImproveFilteredFindings(pid) {
    const listBox = el("improve-findings");
    if (!listBox || !lastFindingsReport) return;
    clear(listBox);
    const q = (el("improve-search-filter")?.value || "").trim().toLowerCase();
    const findings = (lastFindingsReport.findings || []).filter(
      (f) =>
        Boolean(lastFindingsReport.pagination) ||
        !q ||
        String(f.rule_id || "").toLowerCase().includes(q) ||
        String(f.title || "").toLowerCase().includes(q) ||
        String(f.file || "").toLowerCase().includes(q) ||
        String(f.symbol || "").toLowerCase().includes(q)
    );
    if (!findings.length) {
      listBox.appendChild(make("div", { cls: "learn-card", text: "No findings matched the current filters." }));
      return;
    }

    for (const f of findings.slice(0, improveShowLimit)) {
      const card = make("div", { cls: "learn-card" });
      const head = make("div", { cls: "card-head" });
      head.appendChild(make("strong", { text: `${f.rule_id} — ${f.title}` }));
      const badges = make("div", { cls: "btn-row" });
      badges.appendChild(make("span", { cls: f.severity === "critical" ? "pill pill-err" : "pill pill-warn", text: f.severity }));
      badges.appendChild(make("span", { cls: "pill pill-muted", text: f.category }));
      badges.appendChild(make("span", { cls: "pill pill-info", text: f.status === "reviewed" ? "verified" : "curated rule" }));
      head.appendChild(badges);
      card.appendChild(head);

      const locBtn = make("button", {
        cls: "btn-link",
        type: "button",
        text: `${f.file}:${f.start_line}-${f.end_line} (${f.symbol || "module"})`,
      });
      locBtn.addEventListener("click", () => {
        window.RepoLensApp?.openSource(f.file, Math.max(1, f.start_line - 4), f.end_line + 12, f.start_line, f.end_line);
      });
      card.appendChild(locBtn);

      const detP = make("p");
      fmtInline(detP, f.detail || "");
      card.appendChild(detP);
      if (f.evidence_excerpt) card.appendChild(make("pre", { cls: "code-pre", text: f.evidence_excerpt }));
      if (f.how_to_improve) {
        const tipP = make("p", { cls: "small-note" });
        fmtInline(tipP, `Remediation: ${f.how_to_improve}`);
        card.appendChild(tipP);
      }

      const stRow = make("div", { cls: "btn-row" });
      const stLbl = make("span", { cls: "small-note", text: `Status: ${f.user_status || "open"}` });
      stRow.appendChild(stLbl);
      for (const stVal of ["open", "reviewed", "fixed", "ignored"]) {
        const b = make("button", {
          cls: f.user_status === stVal ? "btn-primary btn-compact" : "btn-secondary btn-compact",
          type: "button",
          text: stVal,
        });
        b.addEventListener("click", async () => {
          await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/findings/${encodeURIComponent(f.fingerprint)}/status`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: stVal }),
          });
          f.user_status = stVal;
          stLbl.textContent = `Status: ${stVal}`;
          toast(`Marked ${f.rule_id} as ${stVal}`);
        });
        stRow.appendChild(b);
      }
      card.appendChild(stRow);
      listBox.appendChild(card);
    }

    const pagination = lastFindingsReport.pagination;
    if (pagination) {
      const controls = make("div", { cls: "btn-row" });
      const previous = make("button", { cls: "btn-secondary", type: "button", text: "Previous" });
      previous.disabled = findingsOffset === 0;
      previous.addEventListener("click", () => loadImproveFindings(Math.max(0, findingsOffset - improveShowLimit)));
      const next = make("button", { cls: "btn-secondary", type: "button", text: "Next" });
      next.disabled = !pagination.has_more;
      next.addEventListener("click", () => loadImproveFindings(findingsOffset + improveShowLimit));
      controls.append(previous, make("span", { cls: "small-note", text: `Showing ${findingsOffset + 1}–${findingsOffset + findings.length} of ${pagination.total}` }), next);
      listBox.appendChild(controls);
    } else if (findings.length > improveShowLimit) {
      const more = make("button", {
        cls: "btn-secondary",
        type: "button",
        text: `Show more (${findings.length - improveShowLimit} remaining)`,
      });
      more.addEventListener("click", () => {
        improveShowLimit += 40;
        renderImproveFilteredFindings(pid);
      });
      listBox.appendChild(more);
    }
  }

  async function loadImproveFindings(offset = 0) {
    const pid = await ensureProject();
    if (!pid) return;
    const request = ++findingsRequest;
    findingsOffset = offset;
    improveShowLimit = 25;
    const sum = el("improve-summary");
    const chkBox = el("improve-checklist");
    const listBox = el("improve-findings");
    clear(sum);
    clear(chkBox);
    clear(listBox);
    chkBox.appendChild(make("p", { cls: "small-note", text: "Scanning repository quality & security rules…" }));

    const cat = el("improve-cat-filter")?.value || "";
    const sev = el("improve-sev-filter")?.value || "";
    const excl = el("chk-improve-excl-noise")?.checked !== false;
    const data = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/learn/findings?category=${encodeURIComponent(cat)}&severity=${encodeURIComponent(sev)}&exclude_noise=${excl ? "true" : "false"}&scope=${excl ? "production" : "all"}&limit=25&offset=${offset}&q=${encodeURIComponent((el("improve-search-filter")?.value || "").trim())}`
    );
    if (request !== findingsRequest || window.RepoLensApp?.getProjectId() !== pid) return;
    lastFindingsReport = data;

    clear(sum);
    sum.appendChild(make("span", { cls: "pill pill-info", text: `Total: ${data.total_findings || 0}` }));
    for (const [k, v] of Object.entries(data.by_severity || {})) {
      sum.appendChild(make("span", { cls: k === "critical" ? "pill pill-err" : "pill pill-warn", text: `${k}: ${v}` }));
    }

    clear(chkBox);
    const vc = data.vibe_checklist || [];
    const vcCard = make("div", { cls: "learn-card" });
    vcCard.appendChild(make("h4", { text: `Pre-Interview Quality Checklist (${vc.length} checks)` }));
    if (vc.length) {
      const ul = make("ul", { cls: "stmt-list" });
      for (const item of vc) {
        const li = make("li");
        const passed = item.status === "passed";
        const fcnt = Number(item.finding_count ?? item.count ?? 0);
        li.appendChild(
          make("span", {
            cls: passed ? "pill pill-safe" : "pill pill-warn",
            text: passed ? "PASS (0)" : `ATTENTION (${fcnt})`,
          })
        );
        li.appendChild(document.createTextNode(` ${item.title || item.label || item.id}`));
        if (!passed && item.advice) {
          li.appendChild(make("span", { cls: "small-note", text: ` — ${item.advice}` }));
        }
        ul.appendChild(li);
      }
      vcCard.appendChild(ul);
    }
    chkBox.appendChild(vcCard);
    renderImproveFilteredFindings(pid);
  }

  // -------------------------------------------------------------------------
  // IMPACT TAB (High-Risk Files + Hop Depth + Change Impact + Doc Tracking)
  // -------------------------------------------------------------------------
  async function loadImpactFragile() {
    const pid = await ensureProject();
    if (!pid) return;
    const out = el("impact-fragile-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Computing high-risk files & change impact…" }));
    const hops = el("impact-hops-select")?.value || "3";
    const excl = el("chk-impact-excl-noise")?.checked !== false;
    const data = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/impact?top=30&max_hops=${encodeURIComponent(hops)}&exclude_noise=${excl ? "true" : "false"}`
    );
    clear(out);
    const fragile = data.fragile?.fragile_files || [];
    const card = make("div", { cls: "learn-card" });
    card.appendChild(make("h4", { text: `High-Risk Files (Top ${fragile.length}, ${hops}-hop depth)` }));
    card.appendChild(make("p", { cls: "small-note", text: data.fragile?.note || "" }));

    if (fragile.length) {
      const wrap = make("div", { cls: "table-scroll" });
      const tbl = make("table", { cls: "data-table" });
      const thead = make("thead");
      const hr = make("tr");
      for (const c of ["File", "Risk", "Direct", "Transitive", "Max CCN", "Tests", "Actions"]) {
        hr.appendChild(make("th", { text: c }));
      }
      thead.appendChild(hr);
      tbl.appendChild(thead);
      const tbody = make("tbody");
      for (const ff of fragile) {
        const tr = make("tr");
        const fTd = make("td");
        const fb = make("button", { cls: "btn-link", type: "button", text: ff.file });
        fb.addEventListener("click", () => window.RepoLensApp?.openSource(ff.file, null, null));
        fTd.appendChild(fb);
        tr.appendChild(fTd);
        const rTd = make("td");
        rTd.appendChild(make("span", { cls: ff.risk_tier === "high" ? "pill pill-err" : ff.risk_tier === "medium" ? "pill pill-warn" : "pill pill-safe", text: ff.risk_tier }));
        tr.appendChild(rTd);
        tr.appendChild(make("td", { text: String(ff.direct_dependants_count) }));
        tr.appendChild(make("td", { text: String(ff.transitive_dependants_count) }));
        tr.appendChild(make("td", { text: String(ff.max_cyclomatic) }));
        tr.appendChild(make("td", { text: String((ff.covering_tests || []).length) }));
        const actTd = make("td");
        const row = make("div", { cls: "btn-row" });
        const tb = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Trace" });
        tb.addEventListener("click", () => {
          if (el("impact-target-input")) el("impact-target-input").value = ff.file;
          traceTargetBlastRadius(ff.file);
        });
        const db = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Structured Doc" });
        db.addEventListener("click", () => {
          el("docs-type-select").value = "file_block";
          el("docs-target-input").value = ff.file;
          window.RepoLensApp?.switchWorkspaceTab("docs");
          el("btn-docs-generate")?.click();
        });
        row.append(tb, db);
        actTd.appendChild(row);
        tr.appendChild(actTd);
        tbody.appendChild(tr);
      }
      tbl.appendChild(tbody);
      wrap.appendChild(tbl);
      card.appendChild(wrap);
    }
    out.appendChild(card);
  }

  async function traceTargetBlastRadius(explicitTarget) {
    const pid = await ensureProject();
    if (!pid) return;
    const tgt = (explicitTarget || el("impact-target-input")?.value || "").trim();
    if (!tgt) return;
    const hops = el("impact-hops-select")?.value || "3";
    const out = el("impact-target-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: `Tracing ${hops}-hop change impact for ${tgt}…` }));
    try {
      const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/impact?target=${encodeURIComponent(tgt)}&max_hops=${encodeURIComponent(hops)}`);
      const br = data.target_blast_radius || {};
      clear(out);
      const card = make("div", { cls: "learn-card" });
      card.appendChild(make("h4", { text: `Change Impact (${br.target_kind}): ${br.target}` }));
      card.appendChild(make("p", { cls: "small-note", text: `Impacted files: ${br.total_impacted_files || 0} · Covering tests: ${(br.covering_tests || []).length}` }));
      for (const [hop, items] of Object.entries(br.transitive_dependants_by_hop || {})) {
        card.appendChild(make("strong", { text: `Hop ${hop} (${items.length}):` }));
        const ul = make("ul", { cls: "stmt-list" });
        for (const it of items.slice(0, 18)) {
          const li = make("li");
          const lbl = typeof it === "string" ? it : `${it.qualified_name} (${it.file}:${it.start_line})`;
          const b = make("button", { cls: "btn-link", type: "button", text: lbl });
          const fpath = typeof it === "string" ? it : it.file;
          const sln = typeof it === "string" ? 1 : (it.start_line || 1);
          b.addEventListener("click", () => window.RepoLensApp?.openSource(fpath, Math.max(1, sln - 4), sln + 30, sln, sln));
          li.appendChild(b);
          ul.appendChild(li);
        }
        card.appendChild(ul);
      }
      out.appendChild(card);
    } catch (err) {
      clear(out);
      out.appendChild(make("div", { cls: "inline-error", text: err.message }));
    }
  }

  async function runGitImpact(staged) {
    const pid = await ensureProject();
    if (!pid) return;
    const out = el("impact-git-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Analyzing code change impact…" }));
    const data = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/impact?${staged ? "staged=true" : "git_diff=true"}`
    );
    const gi = data.git_impact || {};
    clear(out);
    const card = make("div", { cls: "learn-card" });
    card.appendChild(make("h4", { text: `Code Change Impact (${gi.mode || "git"})` }));
    if (!gi.available) {
      card.appendChild(make("p", { cls: "small-note", text: gi.reason || "Git diff unavailable." }));
    } else if (!(gi.changed_files || []).length) {
      card.appendChild(make("p", { cls: "small-note", text: "No uncommitted changes detected in git diff." }));
    } else {
      card.appendChild(make("p", { text: `Changed files: ${gi.changed_files.length} · Symbols: ${(gi.changed_symbols || []).length} · Impacted files: ${(gi.impacted_files || []).length} · Risk: ${gi.risk_score || "medium"}` }));
      if ((gi.changed_symbols || []).length) {
        const ul = make("ul", { cls: "stmt-list" });
        for (const s of gi.changed_symbols.slice(0, 20)) {
          ul.appendChild(make("li", { text: `${s.kind} ${s.qualified_name} (${s.file}:${s.start_line}-${s.end_line})` }));
        }
        card.appendChild(ul);
      }
      const mkCommit = make("button", { cls: "btn-secondary btn-compact", type: "button", text: "Generate Commit Message" });
      mkCommit.addEventListener("click", () => {
        el("docs-type-select").value = "diff_commit";
        el("docs-staged-diff").checked = staged;
        window.RepoLensApp?.switchWorkspaceTab("docs");
        el("btn-docs-generate")?.click();
      });
      card.appendChild(mkCommit);
    }
    out.appendChild(card);
  }

  async function runSnapshotDiffAndStaleDocs() {
    const pid = await ensureProject();
    if (!pid) return;
    const out = el("impact-diff-stale-out");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Scanning repository changes and outdated documentation…" }));
    const excl = el("chk-impact-excl-noise")?.checked !== false;
    const hops = el("impact-hops-select")?.value || "3";
    const diff = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/diff?max_hops=${encodeURIComponent(hops)}&exclude_noise=${excl ? "true" : "false"}`
    );
    clear(out);
    const card = make("div", { cls: "learn-card" });
    const head = make("div", { cls: "card-head" });
    head.appendChild(make("h4", { text: "Documentation Change Tracking Report" }));
    head.appendChild(make("span", { cls: diff.stale ? "pill pill-warn" : "pill pill-safe", text: diff.stale ? "Changes Since Index" : "Up to Date" }));
    card.appendChild(head);
    card.appendChild(
      make("p", {
        cls: "small-note",
        text: `Modified: ${(diff.modified_files || []).length} · Added: ${(diff.added_files || []).length} · Missing: ${(diff.missing_files || []).length} · Outdated doc pages: ${(diff.stale_pages || []).length}`,
      })
    );

    if ((diff.component_changes || []).length) {
      card.appendChild(make("strong", { text: `Component Changes (${diff.component_changes.length})` }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const ch of diff.component_changes.slice(0, 16)) {
        const li = make("li");
        li.appendChild(make("span", { cls: ch.change_class === "interface" ? "pill pill-warn" : "pill pill-muted", text: ch.change_class }));
        li.appendChild(document.createTextNode(" "));
        fmtInline(li, `\`${ch.symbol}\` — ${ch.detail}`);
        ul.appendChild(li);
      }
      card.appendChild(ul);
    }

    if ((diff.stale_pages || []).length) {
      card.appendChild(make("strong", { text: `Outdated Documentation Pages (${diff.stale_pages.length})` }));
      const ul = make("ul", { cls: "stmt-list" });
      for (const sp of diff.stale_pages) {
        const li = make("li");
        const b = make("button", { cls: "btn-link", type: "button", text: `${sp.page} (${sp.reason})` });
        b.addEventListener("click", () => {
          window.RepoLensApp?.switchWorkspaceTab("wiki");
          document.dispatchEvent(new CustomEvent("repolens:open-wiki-page", { detail: { page: sp.page } }));
        });
        li.appendChild(b);
        ul.appendChild(li);
      }
      card.appendChild(ul);
    }
    out.appendChild(card);
  }

  // -------------------------------------------------------------------------
  // PRACTICE / INTERVIEW / SYSTEM DESIGN
  // -------------------------------------------------------------------------
  async function loadQuiz() {
    const pid = await ensureProject();
    if (!pid) return;
    const box = el("quiz-container");
    clear(box);
    box.appendChild(make("p", { cls: "small-note", text: "Generating adaptive quiz…" }));
    const sess = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/quiz?n=5&mode=adaptive`);
    clear(box);
    el("quiz-score-badge").textContent = `${sess.count} questions ready`;
    for (const q of sess.questions || []) {
      const card = make("div", { cls: "learn-card" });
      const qp = make("p");
      fmtInline(qp, q.prompt);
      card.appendChild(qp);
      const fb = make("p", { cls: "small-note" });
      const row = make("div", { cls: "btn-row" });
      for (let idx = 0; idx < q.options.length; idx++) {
        const btn = make("button", { cls: "btn-secondary", type: "button", text: q.options[idx] });
        btn.addEventListener("click", async () => {
          const ok = idx === q.correct_index;
          fb.textContent = `${ok ? "Correct!" : "Not quite."} ${q.explanation}`;
          await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/quiz/answer`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question_id: q.question_id, generator: q.generator, correct: ok }),
          }).catch(() => null);
        });
        row.appendChild(btn);
      }
      card.append(row, fb);
      box.appendChild(card);
    }
  }

  async function loadInterview() {
    const pid = await ensureProject();
    if (!pid) return;
    const wt = el("iv-walkthrough");
    const qs = el("iv-questions");
    clear(wt);
    clear(qs);
    wt.appendChild(make("p", { cls: "small-note", text: "Preparing project walkthrough & questions…" }));
    const mins = el("iv-walkthrough-mins")?.value || "2";
    const role = el("iv-role")?.value || "backend";
    const lvl = el("iv-level")?.value || "entry";
    const mock = Boolean(el("chk-iv-mock")?.checked);
    const data = await api(
      `/api/v1/projects/${encodeURIComponent(pid)}/learn/interview?walkthrough=${mins}&role=${encodeURIComponent(role)}&level=${encodeURIComponent(lvl)}&mock=${mock}`
    );
    clear(wt);
    for (const sec of data.walkthrough?.sections || []) {
      const c = make("div", { cls: "learn-card" });
      c.appendChild(make("h4", { text: sec.title }));
      for (const pt of sec.points || []) {
        const p = make("p");
        fmtInline(p, pt);
        c.appendChild(p);
      }
      wt.appendChild(c);
    }
    clear(qs);
    for (const q of data.questions?.questions || []) {
      const c = make("div", { cls: "learn-card" });
      const head = make("div", { cls: "card-head" });
      head.appendChild(make("strong", { text: `${q.id} (${q.category})` }));
      head.appendChild(renderSourceBadge(q.status));
      c.appendChild(head);
      const qp = make("p");
      fmtInline(qp, q.text || q.question);
      c.appendChild(qp);
      if (q.talking_points && q.talking_points.length) {
        const det = make("details", { cls: "sub-box" });
        det.appendChild(make("summary", { cls: "small-note", text: mock ? "Reveal talking points" : "Suggested talking points" }));
        const ul = make("ul", { cls: "stmt-list" });
        for (const tp of q.talking_points) {
          const li = make("li");
          fmtInline(li, tp);
          ul.appendChild(li);
        }
        det.appendChild(ul);
        c.appendChild(det);
      }
      qs.appendChild(c);
    }
  }

  async function toggleGlossary() {
    const pid = await ensureProject();
    if (!pid) return;
    const box = el("iv-glossary-box");
    if (!box) return;
    if (!box.classList.contains("hidden")) {
      box.classList.add("hidden");
      return;
    }
    box.classList.remove("hidden");
    clear(box);
    const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/glossary`);
    const card = make("div", { cls: "learn-card" });
    card.appendChild(make("h4", { text: "Software Engineering Glossary" }));
    const rawTerms = data.terms || data.glossary || [];
    const terms = Array.isArray(rawTerms) ? rawTerms : Object.values(rawTerms);
    for (const item of terms) {
      card.appendChild(make("p", { text: `${item.term}: ${item.definition || item.meaning || ""}` }));
    }
    box.appendChild(card);
  }

  async function checkExplainBack() {
    const pid = await ensureProject();
    if (!pid) return;
    const target = (el("eb-target")?.value || "").trim();
    const text = (el("eb-text")?.value || "").trim();
    if (!target || !text) return;
    const res = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/explain-back`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level: "function", target, text }),
    });
    const out = el("eb-result");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: res.notice }));
    out.appendChild(make("p", { text: `Coverage: ${Math.round((res.coverage_ratio || 0) * 100)}%` }));
  }

  let cachedDesignData = null;

  function renderDesignView() {
    const out = el("design-output");
    if (!out || !cachedDesignData) return;
    clear(out);
    const data = cachedDesignData;
    const q = (el("design-concept-filter")?.value || "").trim().toLowerCase();

    if (!q) {
      for (const b of data.building_blocks?.blocks || []) {
        if (!b.present) continue;
        const c = make("div", { cls: "learn-card" });
        c.appendChild(make("strong", { text: `Detected block: ${b.title}` }));
        for (const cit of (b.citations || []).slice(0, 3)) {
          c.appendChild(make("p", { cls: "small-note", text: `${cit.file}:${cit.line} — ${cit.evidence}` }));
        }
        out.appendChild(c);
      }
      for (const d of data.scale_drills || []) {
        const c = make("div", { cls: "learn-card" });
        c.appendChild(make("strong", { text: `Scale-it Drill: ${d.title}` }));
        c.appendChild(make("p", { text: d.prompt }));
        out.appendChild(c);
      }
      const prompts = data.classic_prompts?.prompts || data.classic_prompts || [];
      if (Array.isArray(prompts) && prompts.length) {
        const pc = make("div", { cls: "learn-card" });
        pc.appendChild(make("h4", { text: `Classic System Design Prompts (${prompts.length})` }));
        for (const pr of prompts) {
          const det = make("details", { cls: "sub-box" });
          det.appendChild(make("summary", { text: pr.title || pr.prompt || pr.id }));
        det.appendChild(make("p", { text: pr.description || pr.prompt || pr.question || "Review this design in the context of the repository." }));
          pc.appendChild(det);
        }
        out.appendChild(pc);
      }
    }

    const concepts = (data.concepts || []).filter(
      (cn) => !q || String(cn.title || cn.slug || "").toLowerCase().includes(q) || String(cn.summary || "").toLowerCase().includes(q)
    );
    if (concepts.length) {
      const cc = make("div", { cls: "learn-card" });
      cc.appendChild(make("h4", { text: `Concept Notes (${concepts.length})` }));
      for (const cn of concepts.slice(0, 35)) {
        const det = make("details", { cls: "sub-box" });
        det.appendChild(make("summary", { text: `${cn.title || cn.slug} (${cn.category || "concept"})` }));
        if (cn.summary) det.appendChild(make("p", { text: cn.summary }));
        const body = cn.body_markdown || cn.body;
        if (body) {
          const content = make("div", { cls: "md-doc-body" });
          window.RepoLensApp?.renderMarkdownToElement(content, body);
          det.appendChild(content);
        }
        cc.appendChild(det);
      }
      out.appendChild(cc);
    }
  }

  async function loadDesign() {
    const pid = await ensureProject();
    if (!pid) return;
    const out = el("design-output");
    clear(out);
    out.appendChild(make("p", { cls: "small-note", text: "Scanning architectural building blocks & concept notes…" }));
    cachedDesignData = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/design`);
    renderDesignView();
  }

  function showTabError(containerId, err) {
    const box = el(containerId);
    if (!box) return;
    clear(box);
    const c = make("div", { cls: "learn-card" });
    c.appendChild(make("strong", { text: "Could not load view" }));
    c.appendChild(make("p", { cls: "small-note", text: String(err?.message || err) }));
    box.appendChild(c);
  }

  function handleTabLoad(t) {
    if (t === "learn") loadLearnOverview().catch((e) => showTabError("learn-guided-path", e));
    if (t === "read") {
      const lesson = pendingFileLesson;
      pendingFileLesson = false;
      loadReadLines().then(() => lesson ? loadFileLesson() : null).catch((e) => showTabError("read-output", e));
    }
    if (t === "arch") loadArchitecture().catch((e) => showTabError("arch-summary", e));
    if (t === "improve") loadImproveFindings().catch((e) => showTabError("improve-findings", e));
    if (t === "impact") loadImpactFragile().catch((e) => showTabError("impact-fragile-out", e));
    if (t === "practice") loadQuiz().catch((e) => showTabError("quiz-container", e));
    if (t === "interview") loadInterview().catch((e) => showTabError("iv-walkthrough", e));
    if (t === "design") loadDesign().catch((e) => showTabError("design-output", e));
  }

  window.addEventListener("DOMContentLoaded", () => {
    document.addEventListener("repolens:source-lesson", (ev) => {
      pendingReadFile = ev.detail.file;
      pendingFileLesson = true;
      if (el("read-start-line")) el("read-start-line").value = "1";
      if (el("read-end-line")) el("read-end-line").value = "40";
    });
    document.addEventListener("repolens:tab-activated", (ev) => {
      if (ev.detail && ev.detail.tab) handleTabLoad(ev.detail.tab);
    });

    el("read-folder-select")?.addEventListener("change", async () => {
      await ensureReadSelectors();
      loadReadLines().catch((e) => showTabError("read-output", e));
    });
    el("read-file-select")?.addEventListener("change", () => {
      if (el("read-file-input")) el("read-file-input").value = el("read-file-select").value;
      loadReadLines().catch((e) => showTabError("read-output", e));
    });
    el("btn-learn-refresh")?.addEventListener("click", () => loadLearnOverview().catch((e) => showTabError("learn-guided-path", e)));
    el("btn-learn-export")?.addEventListener("click", async () => {
      const pid = await ensureProject();
      if (!pid) return;
      const data = await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/progress/export`);
      downloadFile("repolens-learn-progress.json", JSON.stringify(data, null, 2), "application/json");
      toast("Exported learning progress JSON");
    });
    el("input-learn-import")?.addEventListener("change", async (ev) => {
      const f = ev.target.files && ev.target.files[0];
      const pid = await ensureProject();
      if (!f || !pid) return;
      const raw = await f.text();
      await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/progress/import`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: raw,
      });
      toast("Imported learning progress");
      await loadLearnOverview();
    });
    el("btn-learn-reset")?.addEventListener("click", async () => {
      const pid = await ensureProject();
      if (!pid) return;
      if (!window.confirm("Reset learning progress for this repository? This cannot be undone.")) return;
      await api(`/api/v1/projects/${encodeURIComponent(pid)}/learn/progress/reset`, { method: "POST" });
      await loadLearnOverview();
    });

    el("btn-read-load")?.addEventListener("click", () => loadReadLines().catch((e) => showTabError("read-output", e)));
    el("btn-read-file-lesson")?.addEventListener("click", () => loadFileLesson().catch((e) => showTabError("read-output", e)));
    el("btn-lesson-function")?.addEventListener("click", () => loadSymbolLesson("function").catch((e) => showTabError("read-output", e)));
    el("btn-lesson-class")?.addEventListener("click", () => loadSymbolLesson("class").catch((e) => showTabError("read-output", e)));

    el("btn-arch-load")?.addEventListener("click", () => loadArchitecture().catch((e) => showTabError("arch-summary", e)));
    el("chk-arch-excl-noise")?.addEventListener("change", () => loadArchitecture().catch((e) => showTabError("arch-summary", e)));
    el("btn-arch-lightbox")?.addEventListener("click", () => {
      const svg = el("arch-diagram-svg")?.querySelector("svg");
      if (svg && window.RepoLensGraph) window.RepoLensGraph.openSvgLightbox(svg);
    });
    el("btn-arch-copy-mermaid")?.addEventListener("click", () => {
      const txt = el("arch-diagram-mermaid")?.textContent || "";
      if (txt && navigator.clipboard) {
        navigator.clipboard.writeText(txt);
        toast("Copied Mermaid diagram");
      }
    });

    el("btn-improve-load")?.addEventListener("click", () => loadImproveFindings().catch((e) => showTabError("improve-findings", e)));
    el("improve-cat-filter")?.addEventListener("change", () => loadImproveFindings().catch((e) => showTabError("improve-findings", e)));
    el("improve-sev-filter")?.addEventListener("change", () => loadImproveFindings().catch((e) => showTabError("improve-findings", e)));
    el("chk-improve-excl-noise")?.addEventListener("change", () => loadImproveFindings().catch((e) => showTabError("improve-findings", e)));
    let findingsSearchTimer;
    el("improve-search-filter")?.addEventListener("input", () => {
      clearTimeout(findingsSearchTimer);
      findingsSearchTimer = setTimeout(() => loadImproveFindings().catch((e) => showTabError("improve-findings", e)), 250);
    });
    el("btn-improve-sarif")?.addEventListener("click", async () => {
      const findings = await exportFindings();
      const sarif = {
        version: "2.1.0",
        runs: [
          {
            tool: { driver: { name: "RepoLens" } },
            results: findings.map((f) => ({
              ruleId: f.rule_id,
              level: f.severity === "critical" || f.severity === "major" ? "error" : "warning",
              message: { text: f.detail },
              locations: [{ physicalLocation: { artifactLocation: { uri: f.file }, region: { startLine: f.start_line } } }],
            })),
          },
        ],
      };
      downloadFile("repolens-findings.sarif.json", JSON.stringify(sarif, null, 2), "application/json");
      toast("Downloaded SARIF findings");
    });
    el("btn-improve-md")?.addEventListener("click", async () => {
      const findings = await exportFindings();
      const lines = ["# RepoLens Static Findings", ""];
      for (const f of findings) {
        lines.push(`- **[${f.severity}] ${f.rule_id}** (${f.file}:${f.start_line}): ${f.detail}`);
      }
      downloadFile("repolens-findings.md", lines.join("\n"), "text/markdown");
      toast("Downloaded Markdown findings");
    });

    el("btn-impact-target")?.addEventListener("click", () => traceTargetBlastRadius());
    el("btn-impact-git")?.addEventListener("click", () => runGitImpact(false));
    el("btn-impact-staged")?.addEventListener("click", () => runGitImpact(true));
    el("btn-impact-diff-stale")?.addEventListener("click", () => runSnapshotDiffAndStaleDocs().catch((e) => showTabError("impact-diff-stale-out", e)));
    el("impact-hops-select")?.addEventListener("change", () => loadImpactFragile().catch(() => null));
    el("chk-impact-excl-noise")?.addEventListener("change", () => loadImpactFragile().catch(() => null));

    el("btn-src-explain")?.addEventListener("click", () => {
      const src = window.RepoLensApp?.getCurrentSource();
      if (src && src.file) openInReadTab(src.file, src.startLine || 1, src.endLine || 40);
    });
    el("btn-src-impact")?.addEventListener("click", () => {
      const src = window.RepoLensApp?.getCurrentSource();
      if (src && src.file) {
        if (el("impact-target-input")) el("impact-target-input").value = src.file;
        window.RepoLensApp?.switchWorkspaceTab("impact");
        traceTargetBlastRadius(src.file);
      }
    });

    el("btn-quiz-start")?.addEventListener("click", () => loadQuiz().catch((e) => showTabError("quiz-container", e)));
    el("btn-iv-load")?.addEventListener("click", () => loadInterview().catch((e) => showTabError("iv-walkthrough", e)));
    el("btn-iv-glossary")?.addEventListener("click", () => toggleGlossary().catch((e) => showTabError("iv-glossary-box", e)));
    el("btn-eb-check")?.addEventListener("click", () => checkExplainBack().catch((e) => showTabError("eb-result", e)));
    el("btn-design-load")?.addEventListener("click", () => loadDesign().catch((e) => showTabError("design-output", e)));
    el("design-concept-filter")?.addEventListener("input", renderDesignView);

    document.addEventListener("keydown", (ev) => {
      if (ev.target && ["INPUT", "TEXTAREA", "SELECT"].includes(ev.target.tagName)) return;
      if (ev.key === "p") {
        const chk = el("chk-predict-first");
        if (chk) chk.checked = !chk.checked;
      } else if (ev.key === "e") {
        loadReadLines().catch(() => null);
      }
    });
  });
})();
