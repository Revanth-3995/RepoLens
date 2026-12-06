/* Offline XSS-safe RepoLens Explorer UI Controller (Task D). */
(function () {
  let lastExportJson = null;
  let lastExportMd = "";

  async function apiGet(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  }

  function setTab(tabName) {
    document.querySelectorAll(".tab").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      p.classList.toggle("active", p.id === `panel-${tabName}`);
    });
  }

  async function loadHealthAndTree() {
    const h = await apiGet("/api/health");
    const pill = document.getElementById("health-pill");
    pill.textContent = `${h.root_name || "Repo"} (${h.files_total || 0} files)`;

    const view = document.getElementById("view-select").value;
    const tree = await apiGet(`/api/tree?edge_view=${encodeURIComponent(view)}`);
    const box = document.getElementById("tree-list");
    box.textContent = "";

    for (const f of tree.files || []) {
      const fRow = document.createElement("div");
      fRow.className = "file-item";
      const nm = document.createElement("span");
      nm.textContent = f.path;
      const lg = document.createElement("span");
      lg.textContent = f.language;
      lg.style.color = "#64748b";
      fRow.appendChild(nm);
      fRow.appendChild(lg);
      fRow.addEventListener("click", () => {
        openSource(f.path, 1, 200);
        loadCard("file", f.path);
      });
      box.appendChild(fRow);

      for (const s of (f.symbols || []).slice(0, 12)) {
        const sb = document.createElement("button");
        sb.type = "button";
        sb.className = "sym-btn";
        sb.textContent = `${s.kind}: ${s.name} (L${s.start_line})`;
        sb.addEventListener("click", () => {
          openSource(f.path, Math.max(1, s.start_line - 5), s.end_line + 10, s.start_line);
          loadCard("function", s.id);
          loadNeighbourhood(s.id);
        });
        box.appendChild(sb);
      }
    }
    await loadCard("project", ".");
  }

  async function openSource(file, startLine, endLine, highlightLine) {
    const view = document.getElementById("view-select").value;
    const d = await apiGet(
      `/api/source?file=${encodeURIComponent(file)}&start_line=${startLine}&end_line=${endLine}&edge_view=${encodeURIComponent(view)}`
    );
    document.getElementById("source-title").textContent = `${d.file} (${d.language})`;
    const pBadge = document.getElementById("parse-badge");
    pBadge.textContent = d.parse_status;
    pBadge.classList.remove("hidden");
    const banner = document.getElementById("partial-banner");
    if (d.partial_warning) {
      banner.textContent = d.partial_warning;
      banner.classList.remove("hidden");
    } else {
      banner.classList.add("hidden");
    }
    const sc = document.getElementById("source-code");
    sc.textContent = "";
    for (const row of d.lines || []) {
      const div = document.createElement("div");
      div.className = row.line === highlightLine ? "src-line hl" : "src-line";
      const num = document.createElement("span");
      num.className = "src-num";
      num.textContent = String(row.line);
      const txt = document.createElement("span");
      txt.className = "src-txt";
      txt.textContent = row.text;
      div.appendChild(num);
      div.appendChild(txt);
      sc.appendChild(div);
    }
  }

  async function loadCard(level, target) {
    const view = document.getElementById("view-select").value;
    const d = await apiGet(
      `/api/card?level=${encodeURIComponent(level)}&target=${encodeURIComponent(target)}&edge_view=${encodeURIComponent(view)}`
    );
    lastExportJson = d.card;
    lastExportMd = d.markdown || "";
    document.getElementById("card-output").textContent = lastExportMd;
  }

  async function loadNeighbourhood(nodeId) {
    const view = document.getElementById("view-select").value;
    const depth = document.getElementById("graph-depth").value;
    const d = await apiGet(
      `/api/neighbourhood?node_id=${encodeURIComponent(nodeId)}&depth=${encodeURIComponent(depth)}&edge_view=${encodeURIComponent(view)}`
    );
    document.getElementById("graph-status").textContent =
      `Nodes: ${d.nodes.length}, Edges: ${d.edges.length}` + (d.truncated ? " (truncated at cap)" : "");
    window.RepoLensGraph.renderNeighbourhoodGraph(
      document.getElementById("graph-canvas"),
      document.getElementById("graph-table"),
      d,
      (node) => {
        if (node.file) openSource(node.file, Math.max(1, node.start_line - 5), node.start_line + 30, node.start_line);
        loadNeighbourhood(node.id);
      }
    );
  }

  async function runSearch(ev) {
    if (ev) ev.preventDefault();
    const q = document.getElementById("q-input").value.trim();
    if (!q) return;
    const sys = document.getElementById("system-select").value;
    const view = document.getElementById("view-select").value;
    const data = await apiGet(
      `/api/search?q=${encodeURIComponent(q)}&system=${encodeURIComponent(sys)}&edge_view=${encodeURIComponent(view)}&top_k=12&evidence=true`
    );
    lastExportJson = data;
    lastExportMd = (data.hits || []).map((h) => h.evidence_markdown || "").join("\n---\n");
    document.getElementById("search-meta").textContent =
      `${data.hits.length} results for "${data.query}" using ${data.system} (${data.edge_view}) in ${data.wall_ms} ms`;

    const list = document.getElementById("results-list");
    list.textContent = "";
    for (const h of data.hits || []) {
      const card = document.createElement("div");
      card.className = "hit-card";
      const hdr = document.createElement("div");
      hdr.className = "hit-hdr";
      const strong = document.createElement("strong");
      strong.textContent = `#${h.rank} ${h.qualified_name}`;
      const loc = document.createElement("span");
      loc.textContent = `${h.file}:${h.start_line} (${h.score})`;
      loc.style.color = "#475569";
      hdr.appendChild(strong);
      hdr.appendChild(loc);
      card.appendChild(hdr);

      const acts = document.createElement("div");
      acts.className = "hit-actions";
      const btnSrc = document.createElement("button");
      btnSrc.type = "button";
      btnSrc.className = "small-btn";
      btnSrc.textContent = "View Source";
      btnSrc.addEventListener("click", () => openSource(h.file, Math.max(1, h.start_line - 5), h.end_line + 10, h.start_line));
      const btnGraph = document.createElement("button");
      btnGraph.type = "button";
      btnGraph.className = "small-btn";
      btnGraph.textContent = "Inspect Graph";
      btnGraph.addEventListener("click", () => {
        setTab("graph");
        loadNeighbourhood(h.node_id);
      });
      const btnCard = document.createElement("button");
      btnCard.type = "button";
      btnCard.className = "small-btn";
      btnCard.textContent = "Function Card";
      btnCard.addEventListener("click", () => {
        setTab("card");
        loadCard("function", h.node_id);
      });
      acts.appendChild(btnSrc);
      acts.appendChild(btnGraph);
      acts.appendChild(btnCard);
      card.appendChild(acts);

      if (h.evidence && h.evidence.statements) {
        const ul = document.createElement("ul");
        ul.className = "stmt-list";
        for (const st of h.evidence.statements) {
          const li = document.createElement("li");
          const bdg = document.createElement("span");
          bdg.className = "stmt-badge";
          bdg.textContent = st.label;
          li.appendChild(bdg);
          li.appendChild(document.createTextNode(st.text));
          ul.appendChild(li);
        }
        card.appendChild(ul);
      }
      list.appendChild(card);
    }
    setTab("evidence");
  }

  function downloadText(filename, content) {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".tab[data-tab]").forEach((b) => {
      b.addEventListener("click", () => setTab(b.dataset.tab));
    });
    document.getElementById("search-form").addEventListener("submit", runSearch);
    document.getElementById("btn-project-card").addEventListener("click", () => {
      setTab("card");
      loadCard("project", ".");
    });
    document.getElementById("btn-export-md").addEventListener("click", () => {
      downloadText("repolens_export.md", lastExportMd || "");
    });
    document.getElementById("btn-export-json").addEventListener("click", () => {
      downloadText("repolens_export.json", JSON.stringify(lastExportJson || {}, null, 2));
    });
    loadHealthAndTree().catch((err) => {
      document.getElementById("health-pill").textContent = "Error: " + err.message;
    });
  });
})();
