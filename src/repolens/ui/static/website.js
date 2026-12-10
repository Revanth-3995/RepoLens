/* RepoLens Product Website Interactive Controller (Zero-CDN / Zero-HTML-injection / CSP-safe) */
(() => {
  "use strict";

  const META_CSRF = document.querySelector('meta[name="repolens-csrf"]')?.getAttribute("content") || "";
  const el = (id) => document.getElementById(id);

  function clear(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
  }

  function make(tag, opts) {
    const n = document.createElement(tag);
    if (!opts) return n;
    if (opts.cls) n.className = opts.cls;
    if (opts.text !== undefined && opts.text !== null) n.textContent = String(opts.text);
    if (opts.type) n.type = String(opts.type);
    if (opts.title) n.title = String(opts.title);
    if (opts.href) n.setAttribute("href", String(opts.href));
    return n;
  }

  // ---------------------------------------------------------------------------
  // 1. Unified Theme Integration (Delegates to window.RepoLensTheme)
  // ---------------------------------------------------------------------------
  function initTheme() {
    const btn = el("site-theme-btn");
    const themeApi = window.RepoLensTheme;
    if (!btn || !themeApi) return;
    themeApi.subscribe((mode, resolved) => {
      btn.title = `Theme: ${themeApi.label(mode)} (${resolved}) — Click to switch`;
      btn.setAttribute("aria-label", `Theme: ${themeApi.label(mode)}. Click to switch`);
    });
    btn.addEventListener("click", () => themeApi.cycle());
  }

  function initMobileNav() {
    const toggle = el("mobile-menu-toggle");
    const drawer = el("mobile-nav-drawer");
    if (!toggle || !drawer) return;

    toggle.addEventListener("click", () => {
      const open = drawer.classList.toggle("hidden") === false;
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    for (const a of drawer.querySelectorAll("a")) {
      a.addEventListener("click", () => {
        drawer.classList.add("hidden");
        toggle.setAttribute("aria-expanded", "false");
      });
    }
  }

  function initRevealsAndSpy() {
    const reveals = document.querySelectorAll(".reveal");
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || typeof IntersectionObserver !== "function") {
      for (const r of reveals) r.classList.add("is-visible");
    } else {
      const obs = new IntersectionObserver(
        (entries) => {
          for (const e of entries) {
            if (e.isIntersecting) {
              e.target.classList.add("is-visible");
              obs.unobserve(e.target);
            }
          }
        },
        { threshold: 0.08 }
      );
      for (const r of reveals) obs.observe(r);
    }

    const navLinks = Array.from(document.querySelectorAll(".nav-link[data-nav]"));
    if (!navLinks.length || typeof IntersectionObserver !== "function") return;
    const spyObs = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          const sid = e.target.id;
          for (const nl of navLinks) {
            nl.classList.toggle("is-active", nl.dataset.nav === sid);
          }
        }
      },
      { rootMargin: "-25% 0px -65% 0px" }
    );
    for (const nl of navLinks) {
      const sec = document.getElementById(nl.dataset.nav || "");
      if (sec) spyObs.observe(sec);
    }
  }

  // ---------------------------------------------------------------------------
  // 2. Hero Interactive Graph Inspector
  // ---------------------------------------------------------------------------
  const HERO_NODES = {
    core: {
      tag: "GraphIR Core",
      desc: "Unified SQLite v3 snapshot holding AST files, parsed definitions, typed CALLS/IMPORTS edges, and deterministic metrics across 7 languages.",
    },
    arch: {
      tag: "Architecture Map",
      desc: "Infers system layers, traces CLI/HTTP call chains, detects Tarjan SCC cycles, and maps build/CI artifacts from statically resolved symbols.",
    },
    deps: {
      tag: "Dependency Graph",
      desc: "Explore direct callers, transitive callees, package coupling, and edge resolution confidence right beside source definitions.",
    },
    files: {
      tag: "Source Files",
      desc: "Tree-sitter CST parsing indexes functions, classes, signatures, docstrings, and cyclomatic complexity across local repositories.",
    },
    impact: {
      tag: "Change Impact Analysis",
      desc: "Calculate k-hop downstream dependents, rank high-risk files, detect source signature changes, and flag outdated documentation before shipping.",
    },
    docs: {
      tag: "Repository Documentation",
      desc: "Generate hierarchical documentation in dependency order plus 5 Documentation Generator templates anchored to exact source lines.",
    },
    search: {
      tag: "Intelligent Code Search",
      desc: "Deterministic Hybrid Code Retrieval combines exact matching, fielded BM25F, 1-hop graph signals, and PageRank with Search Result Explanations.",
    },
  };

  function initHeroInteractive() {
    const svg = el("hero-system-svg");
    const tagEl = el("hero-readout-tag");
    const descEl = el("hero-readout-desc");
    if (!svg || !tagEl || !descEl) return;

    function selectHeroNode(key) {
      const info = HERO_NODES[key] || HERO_NODES.arch;
      tagEl.textContent = info.tag;
      descEl.textContent = info.desc;

      for (const n of svg.querySelectorAll("[data-hero-node]")) {
        n.classList.toggle("is-active", n.dataset.heroNode === key);
      }
      for (const edge of svg.querySelectorAll("[data-node-edge]")) {
        const hi = key === "core" || edge.dataset.nodeEdge === key;
        edge.classList.toggle("is-highlighted", hi);
      }
    }

    selectHeroNode("arch");
    for (const node of svg.querySelectorAll("[data-hero-node]")) {
      const k = node.dataset.heroNode;
      node.addEventListener("mouseenter", () => selectHeroNode(k));
      node.addEventListener("click", () => selectHeroNode(k));
      node.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          selectHeroNode(k);
        }
      });
    }
  }

  // ---------------------------------------------------------------------------
  // 3. Product Showcase Interactive Mini-Previews (A–G)
  // ---------------------------------------------------------------------------
  const EXPLORE_SAMPLES = {
    server: {
      badge: "src/repolens/ui/server.py · python",
      code:
        "def create_ui_app(...) -> FastAPI:\n" +
        "    store = ProjectStore(resolved_data_dir)\n" +
        "    state = _ServerState(store=store, ...)\n" +
        "    # Deterministic GraphIR + Hybrid Search + Studio UI",
    },
    wiki: {
      badge: "src/repolens/comprehend/wiki.py · python",
      code:
        "def build_in_app_wiki_catalog(graph: GraphIR) -> dict:\n" +
        "    modules = _discover_modules(graph, exclude_noise=True)\n" +
        "    topo_order, deps_out, rev_in = compute_module_topo_order(graph, modules)\n" +
        "    return {'modules_count': len(modules), 'nodes': tree_nodes}",
    },
    hybrid: {
      badge: "src/repolens/ask/hybrid_rag.py · python",
      code:
        "def hybrid_search(graph, idx, adj, *, query: str, filters=None):\n" +
        "    # RRF fuses B0 (exact), B2 (BM25F), B3 (1-hop), optional B5 (dense)\n" +
        "    return {'hits': ranked_hits, 'latency_ms': elapsed_ms}",
    },
    impact: {
      badge: "src/repolens/learn/impact.py · python",
      code:
        "def analyze_target_blast_radius(graph, *, target: str, max_hops: int = 3):\n" +
        "    # BFS across resolved CALLS + IMPORTS edges to list affected files & tests\n" +
        "    return {'direct_dependants': direct, 'covering_tests': tests}",
    },
  };

  const ARCH_LAYERS = {
    api: {
      title: "Layer: API / UI Surface",
      sub: "Exposes deterministic HTTP routes & CSP-safe Studio workflows over local indexes.",
    },
    domain: {
      title: "Layer: Comprehension & Search Engines",
      sub: "Computes hybrid code retrieval, repository documentation, change impact analysis, and guided lessons.",
    },
    graph: {
      title: "Layer: GraphIR & Language Parsers",
      sub: "7 Tree-sitter grammars extract functions, classes, signatures, calls, imports, and CCN.",
    },
    store: {
      title: "Layer: SQLite Storage Persistence",
      sub: "Immutable repolens.db Schema v3 snapshot + learn.db Schema v2 for chats & progress.",
    },
  };

  const DOC_TEMPLATES = {
    readme:
      "# RepoLens — System Overview & Developer Guide\n" +
      "> Generated offline from deterministic static analysis.\n\n" +
      "## Entry Points & High-Risk Files\n" +
      "- src/repolens/ui/server.py (Direct dependants: 14 | Max CCN: 28)\n" +
      "- Links verified directly to parsed AST spans.",
    wiki:
      "# Module: src/repolens/ask\n" +
      "[<- Back to Overview](overview.md)\n\n" +
      "- Dependency Order #4 · Depends on: graph, retrieve\n" +
      "- Used by: ui/server.py, cli.py\n" +
      "- Verified symbols: hybrid_search, evaluate_retrieval_systems",
    file_block:
      "# Structured Code Documentation: src/repolens/ask/hybrid_rag.py\n" +
      "## 1. SUMMARY — Multi-signal Search Ranking Engine & evaluator.\n" +
      "## 2. LOGIC — 5 functions indexed | Top CCN: 14.\n" +
      "## 3. ARCHITECTURAL IMPACT — Depended on by ui/server.py.",
    diff_commit:
      "# Proposed Conventional Commit\n" +
      "feat(learn): add O(V+E) component change tracking & doc check\n\n" +
      "Modified interfaces: analyze_workspace_diff_and_stale_docs\n" +
      "Outdated documentation pages: overview.md, src_learn.md",
  };

  const MODE_PRESETS = {
    static: {
      title: "Mode 1: Deterministic Static Analysis (Default · Zero AI)",
      desc: "Tree-sitter AST graph, Repository Documentation, Change Impact Analysis, and Security Findings operate 100% deterministically with identical hashes across runs.",
      badges: ["Offline Ready", "Zero GPU Required", "Bit-Reproducible"],
    },
    hybrid: {
      title: "Mode 2: Hybrid Code Retrieval (Zero AI)",
      desc: "Combines exact identifier matching, fielded BM25F, 1-hop graph propagation, and PageRank with Search Result Explanation cards.",
      badges: ["Sub-second Search", "Metadata Filters", "Quality Evaluation"],
    },
    ollama: {
      title: "Mode 3: Local AI Mode (Opt-In Ollama)",
      desc: "Connects only when explicitly enabled to synthesize grounded source explanations locally via Ollama. Disabled automatically under --offline.",
      badges: ["Localhost Provider", "Token Streaming", "Configurable Temp & Ctx"],
    },
  };

  function initShowcases() {
    // A. Explorer buttons
    const expBtns = document.querySelectorAll("[data-explore-file]");
    for (const b of expBtns) {
      b.addEventListener("click", () => {
        for (const x of expBtns) x.classList.toggle("is-selected", x === b);
        const item = EXPLORE_SAMPLES[b.dataset.exploreFile] || EXPLORE_SAMPLES.server;
        if (el("sc-explorer-badge")) el("sc-explorer-badge").textContent = item.badge;
        if (el("sc-explorer-pre")) el("sc-explorer-pre").textContent = item.code;
      });
    }

    // B. Architecture layers
    const layerBtns = document.querySelectorAll("[data-layer-pick]");
    for (const b of layerBtns) {
      b.addEventListener("click", () => {
        const k = b.dataset.layerPick;
        for (const x of layerBtns) x.classList.toggle("is-selected", x === b);
        for (const band of document.querySelectorAll(".arch-band[data-band]")) {
          const box = band.querySelector(".arch-box");
          if (box) box.classList.toggle("arch-box-active", band.dataset.band === k);
        }
        const info = ARCH_LAYERS[k] || ARCH_LAYERS.api;
        if (el("sc-arch-caption-title")) el("sc-arch-caption-title").textContent = info.title;
        if (el("sc-arch-caption-sub")) el("sc-arch-caption-sub").textContent = info.sub;
      });
    }

    // C. Impact toggle
    const impBtns = document.querySelectorAll("[data-impact-state]");
    for (const b of impBtns) {
      b.addEventListener("click", () => {
        for (const x of impBtns) x.classList.toggle("is-selected", x === b);
        const isAfter = b.dataset.impactState === "after";
        if (el("sc-imp-status")) el("sc-imp-status").textContent = isAfter ? "1 Signature Changed" : "Clean";
        if (el("sc-imp-hops")) el("sc-imp-hops").textContent = isAfter ? "4 callers · 2 tests" : "0 impacted";
        if (el("sc-imp-docs")) el("sc-imp-docs").textContent = isAfter ? "2 outdated docs" : "0 outdated";
        if (el("sc-imp-detail")) {
          el("sc-imp-detail").textContent = isAfter
            ? "Signature change in validate_token() affects service.py, app.py, test_core.py, and marks overview.md + src.md as outdated documentation."
            : "All indexed files match on-disk SHA-256 hashes. No documentation drift detected.";
        }
      });
    }

    // D. Docs template switcher
    const docBtns = document.querySelectorAll("[data-doc-tpl]");
    for (const b of docBtns) {
      b.addEventListener("click", () => {
        for (const x of docBtns) x.classList.toggle("is-selected", x === b);
        if (el("sc-docs-pre")) {
          el("sc-docs-pre").textContent = DOC_TEMPLATES[b.dataset.docTpl] || DOC_TEMPLATES.readme;
        }
      });
    }

    // G. Mode selector
    const modeBtns = document.querySelectorAll("[data-mode-pick]");
    for (const b of modeBtns) {
      b.addEventListener("click", () => {
        for (const x of modeBtns) x.classList.toggle("is-selected", x === b);
        const m = MODE_PRESETS[b.dataset.modePick] || MODE_PRESETS.static;
        if (el("sc-mode-title")) el("sc-mode-title").textContent = m.title;
        if (el("sc-mode-desc")) el("sc-mode-desc").textContent = m.desc;
        const bag = el("sc-mode-badges");
        if (bag) {
          clear(bag);
          for (const lbl of m.badges) {
            bag.appendChild(make("span", { cls: "pill-mini pill-mini-ok", text: lbl }));
          }
        }
      });
    }
  }

  // ---------------------------------------------------------------------------
  // 4. Section 5 — Interactive Sample Repository Demo (demo_repo)
  // ---------------------------------------------------------------------------
  const DEMO_FILES = {
    "python/auth.py": {
      lang: "python",
      symbols: ["verify_token (L4)", "authorize_request (L12)"],
      callers: ["python/routes.py:18 -> authorize_request", "js/client.js:9 -> /authorize"],
      code:
        "1  \"\"\"Authentication and token checks for demo_repo.\"\"\"\n" +
        "2  \n" +
        "3  def verify_token(token: str) -> bool:\n" +
        "4      cleaned = token.strip()\n" +
        "5      return len(cleaned) >= 6 and cleaned.startswith('rl_')\n" +
        "6  \n" +
        "7  def authorize_request(token: str, role: str) -> dict:\n" +
        "8      if not verify_token(token):\n" +
        "9          return {'allowed': False, 'reason': 'invalid_token'}\n" +
        "10     return {'allowed': True, 'role': role}",
    },
    "python/routes.py": {
      lang: "python",
      symbols: ["handle_authorize (L14)", "dispatch_job (L24)"],
      callers: ["HTTP POST /authorize -> handle_authorize"],
      code:
        "1  from python.auth import authorize_request\n" +
        "2  \n" +
        "3  def handle_authorize(payload: dict) -> dict:\n" +
        "4      decision = authorize_request(payload['token'], payload.get('role', 'viewer'))\n" +
        "5      if not decision['allowed']:\n" +
        "6          return {'status': 403, 'error': decision['reason']}\n" +
        "7      return {'status': 200, 'job': dispatch_job(payload)}",
    },
    "go/worker.go": {
      lang: "go",
      symbols: ["ProcessQueue (L11)", "retryWithBackoff (L26)"],
      callers: ["main.go -> ProcessQueue"],
      code:
        "1  package worker\n" +
        "2  \n" +
        "3  // ProcessQueue drains pending repository index tasks.\n" +
        "4  func ProcessQueue(items []string) int {\n" +
        "5      processed := 0\n" +
        "6      for _, item := range items { processed += handleItem(item) }\n" +
        "7      return processed\n" +
        "8  }",
    },
    "js/client.js": {
      lang: "javascript",
      symbols: ["submitRequest (L6)", "parseSession (L19)"],
      callers: ["UI Button -> submitRequest"],
      code:
        "1  // Demo JS API client calling Python authorization handler\n" +
        "2  export function submitRequest(token, payload) {\n" +
        "3    if (!token) return { ok: false, status: 401 };\n" +
        "4    return { endpoint: '/authorize', token, payload };\n" +
        "5  }",
    },
  };

  function initInteractiveDemo() {
    const stage = el("demo-stage");
    const tabs = document.querySelectorAll(".demo-tab[data-demo-tab]");
    if (!stage || !tabs.length) return;

    const demoState = {
      tab: "explore",
      selectedFile: "python/auth.py",
      impactTarget: "python/auth.py",
      query: "authorize_request",
    };

    function renderExploreView() {
      const grid = make("div", { cls: "demo-two-col" });
      const sidebar = make("div", { cls: "demo-sidebar-list" });
      sidebar.appendChild(make("span", { cls: "track-kicker", text: "SAMPLE FILES (demo_repo)" }));

      for (const fname of Object.keys(DEMO_FILES)) {
        const b = make("button", {
          cls: fname === demoState.selectedFile ? "mini-tree-item is-selected" : "mini-tree-item",
          type: "button",
          text: `${fname} (${DEMO_FILES[fname].lang})`,
        });
        b.addEventListener("click", () => {
          demoState.selectedFile = fname;
          renderDemo();
        });
        sidebar.appendChild(b);
      }

      const fdata = DEMO_FILES[demoState.selectedFile];
      const main = make("div", { cls: "demo-main-card" });
      const head = make("div", { cls: "mini-code-head" });
      head.appendChild(make("strong", { text: `${demoState.selectedFile} · Symbols: ${fdata.symbols.join(", ")}` }));
      head.appendChild(make("span", { cls: "pill-mini pill-mini-ok", text: "Parsed AST" }));
      main.appendChild(head);
      main.appendChild(make("pre", { cls: "mini-pre", text: fdata.code }));
      main.appendChild(make("p", { cls: "impact-sim-note", text: `Resolved callers: ${fdata.callers.join(" · ")}` }));

      grid.append(sidebar, main);
      stage.appendChild(grid);
    }

    function renderArchView() {
      const card = make("div", { cls: "demo-main-card" });
      card.appendChild(make("strong", { text: "Cross-Language Layer & Dependency Map (Sample demo_repo)" }));
      card.appendChild(
        make("p", {
          cls: "impact-sim-note",
          text: "Observed layers across Python handlers, Go background worker, and JavaScript API client:",
        })
      );

      const flowGrid = make("div", { cls: "impact-metrics-row" });
      const layers = [
        ["1. Client / UI", "js/client.js -> calls POST /authorize"],
        ["2. Routes Layer", "python/routes.py -> imports python/auth.py"],
        ["3. Auth & Worker Core", "python/auth.py · go/worker.go (leaf domain)"],
      ];
      for (const [title, desc] of layers) {
        const box = make("div", { cls: "impact-stat" });
        box.appendChild(make("span", { cls: "impact-stat-val", text: title }));
        box.appendChild(make("span", { cls: "impact-stat-lbl", text: desc }));
        flowGrid.appendChild(box);
      }
      card.appendChild(flowGrid);
      stage.appendChild(card);
    }

    function renderImpactView() {
      const card = make("div", { cls: "demo-main-card" });
      const row = make("div", { cls: "arch-layer-pills" });
      const targets = [
        { file: "python/auth.py", hop1: "python/routes.py", hop2: "js/client.js", risk: "High Fan-In Core", docs: "overview.md, python.md" },
        { file: "python/routes.py", hop1: "js/client.js", hop2: "(entry leaf)", risk: "Medium Handler", docs: "python.md" },
        { file: "go/worker.go", hop1: "go/worker_test.go", hop2: "(isolated worker)", risk: "Low Leaf", docs: "go.md" },
      ];
      for (const t of targets) {
        const b = make("button", {
          cls: t.file === demoState.impactTarget ? "layer-chip is-selected" : "layer-chip",
          type: "button",
          text: `Inspect Impact: ${t.file}`,
        });
        b.addEventListener("click", () => {
          demoState.impactTarget = t.file;
          renderDemo();
        });
        row.appendChild(b);
      }
      card.appendChild(row);

      const cur = targets.find((x) => x.file === demoState.impactTarget) || targets[0];
      const mRow = make("div", { cls: "impact-metrics-row" });
      for (const [lbl, val] of [
        ["1-Hop Dependents", cur.hop1],
        ["2-Hop Propagation", cur.hop2],
        ["Outdated Docs", cur.docs],
      ]) {
        const st = make("div", { cls: "impact-stat" });
        st.appendChild(make("span", { cls: "impact-stat-val", text: val }));
        st.appendChild(make("span", { cls: "impact-stat-lbl", text: lbl }));
        mRow.appendChild(st);
      }
      card.appendChild(mRow);
      card.appendChild(make("p", { cls: "impact-sim-note", text: `Risk classification: ${cur.risk}` }));
      stage.appendChild(card);
    }

    function renderWikiView() {
      const card = make("div", { cls: "demo-main-card" });
      const head = make("div", { cls: "mini-code-head" });
      head.appendChild(make("strong", { text: "Repository Documentation & Structured File Preview" }));
      head.appendChild(make("span", { cls: "pill-mini pill-mini-ok", text: "Deterministic Offline Doc" }));
      card.appendChild(head);
      card.appendChild(
        make("pre", {
          cls: "mini-pre",
          text:
            "# Structured Code Documentation: python/auth.py\n" +
            "- Language: python · Role: authentication core\n\n" +
            "## 1. SUMMARY\n" +
            "Validates rl_ prefixed tokens and grants role-based decisions.\n\n" +
            "## 2. LOGIC\n" +
            "- verify_token(token: str) -> bool [L3-L5]\n" +
            "- authorize_request(token: str, role: str) -> dict [L7-L10]\n\n" +
            "## 3. ARCHITECTURAL IMPACT\n" +
            "- Imported by python/routes.py (handle_authorize -> decision)",
        })
      );
      stage.appendChild(card);
    }

    function renderRagView() {
      const card = make("div", { cls: "demo-main-card" });
      const searchBar = make("form", { cls: "demo-search-bar" });
      const inp = make("input", { type: "text" });
      inp.value = demoState.query;
      inp.setAttribute("aria-label", "Search sample repository symbols");
      const subBtn = make("button", { cls: "btn btn-primary btn-sm", type: "submit", text: "Search Sample" });
      searchBar.append(inp, subBtn);
      searchBar.addEventListener("submit", (ev) => {
        ev.preventDefault();
        demoState.query = inp.value.trim() || "authorize_request";
        renderDemo();
      });
      card.appendChild(searchBar);

      const q = demoState.query.toLowerCase();
      const corpus = [
        { sym: "authorize_request", file: "python/auth.py:7", b0: "Exact token", b2: "0.88", b3: "+1-Hop" },
        { sym: "handle_authorize", file: "python/routes.py:3", b0: "Prefix match", b2: "0.74", b3: "+Caller" },
        { sym: "ProcessQueue", file: "go/worker.go:4", b0: "Queue term", b2: "0.69", b3: "+Entry" },
        { sym: "submitRequest", file: "js/client.js:2", b0: "Endpoint ref", b2: "0.61", b3: "+Client" },
      ];
      const matches = corpus.filter(
        (c) => c.sym.toLowerCase().includes(q) || c.file.toLowerCase().includes(q) || q.split(/\s+/).some((t) => c.sym.toLowerCase().includes(t))
      );
      const shown = matches.length ? matches : corpus.slice(0, 2);
      for (const hit of shown) {
        const row = make("div", { cls: "learn-mini-item" });
        row.appendChild(make("span", { cls: "step-num", text: "#" }));
        const info = make("div");
        info.appendChild(make("strong", { text: `${hit.sym} (${hit.file})` }));
        info.appendChild(
          make("p", {
            text: `Attribution -> B0: ${hit.b0} · B2 BM25F: ${hit.b2} · B3 Graph: ${hit.b3}`,
          })
        );
        row.appendChild(info);
        card.appendChild(row);
      }
      stage.appendChild(card);
    }

    function renderDemo() {
      clear(stage);
      if (demoState.tab === "explore") renderExploreView();
      else if (demoState.tab === "arch") renderArchView();
      else if (demoState.tab === "impact") renderImpactView();
      else if (demoState.tab === "wiki") renderWikiView();
      else renderRagView();
    }

    for (const t of tabs) {
      t.addEventListener("click", () => {
        demoState.tab = t.dataset.demoTab;
        for (const x of tabs) {
          const active = x === t;
          x.classList.toggle("is-active", active);
          x.setAttribute("aria-selected", active ? "true" : "false");
        }
        renderDemo();
      });
    }
    renderDemo();

    const realBtn = el("btn-launch-real-demo");
    if (realBtn) {
      realBtn.addEventListener("click", async () => {
        realBtn.disabled = true;
        realBtn.textContent = "Opening Sample in Studio…";
        try {
          const pr = await fetch("/api/v1/projects", { credentials: "same-origin" });
          if (pr.ok) {
            const pdata = await pr.json();
            const readyDemo = (pdata.projects || []).find(
              (p) => p.status === "ready" && (p.source_type === "demo" || String(p.id || "").startsWith("demo-"))
            );
            if (readyDemo) {
              window.location.href = `/app?project=${encodeURIComponent(readyDemo.id)}&tab=overview`;
              return;
            }
          }
        } catch (_err) {
          /* fall through to /app?demo=1 auto-indexer */
        }
        window.location.href = "/app?demo=1&tab=overview";
      });
    }
  }

  // ---------------------------------------------------------------------------
  // 5. Probe Active Local Studio Projects Non-Intrusively
  // ---------------------------------------------------------------------------
  async function probeActiveStudioProject() {
    const pill = el("hero-active-studio-pill");
    if (!pill) return;
    try {
      const resp = await fetch("/api/v1/projects", { credentials: "same-origin" });
      if (!resp.ok) return;
      const data = await resp.json();
      const ready = (data.projects || []).filter((p) => p.status === "ready");
      if (!ready.length) return;
      const first = ready[0];
      pill.textContent = `Ready locally: ${first.name} (${first.files_count || 0} files) -> Open Studio`;
      pill.setAttribute("href", `/app?project=${encodeURIComponent(first.id)}`);
      pill.classList.remove("hidden");
    } catch (_err) {
      /* ignore when offline or starting */
    }
  }

  window.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initMobileNav();
    initRevealsAndSpy();
    initHeroInteractive();
    initShowcases();
    initInteractiveDemo();
    probeActiveStudioProject();
  });
})();
