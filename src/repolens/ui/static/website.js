/* RepoLens Product Website Interactive Controller (Zero-CDN / Zero-HTML-injection / CSP-safe) */
(() => {
  "use strict";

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
  // 1. Unified Theme & Navigation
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
  // 2. Hero Interactive Codebase Constellation
  // ---------------------------------------------------------------------------
  const HERO_NODES = {
    core: {
      tag: "Connected System",
      desc: "Every module, symbol, dependency, doc, and risk signal linked from one local map.",
      href: "/app?demo=1",
      linkText: "Open Demo ->",
    },
    source: {
      tag: "Source Files",
      desc: "Jump directly to files, functions, classes, and exact definition line ranges.",
      href: "/app?demo=1&tab=overview",
      linkText: "Explore Files ->",
    },
    arch: {
      tag: "Architecture",
      desc: "See high-level system layers and how entry points flow through internal modules.",
      href: "/app?demo=1&tab=arch",
      linkText: "View Architecture ->",
    },
    impact: {
      tag: "Change Impact",
      desc: "Identify downstream callers and high-risk files before changing a line of code.",
      href: "/app?demo=1&tab=impact",
      linkText: "Inspect Impact ->",
    },
    search: {
      tag: "Code Search",
      desc: "Find relevant code, callers, and context with transparent, source-backed answers.",
      href: "/app?demo=1&tab=search-rag",
      linkText: "Search Code ->",
    },
    deps: {
      tag: "Dependencies",
      desc: "Trace cross-file calls, imports, and upstream or downstream neighborhoods interactively.",
      href: "/app?demo=1&tab=graph",
      linkText: "Trace Graph ->",
    },
    docs: {
      tag: "Documentation",
      desc: "Browse generated repository guides linked directly to real source definitions.",
      href: "/app?demo=1&tab=wiki",
      linkText: "Read Docs ->",
    },
  };

  function initHeroInteractive() {
    const svg = el("hero-system-svg");
    if (!svg) return;

    const nodes = Array.from(svg.querySelectorAll(".hero-node[data-node]"));
    const links = Array.from(svg.querySelectorAll("[data-link]"));
    const tagEl = el("hero-readout-tag");
    const descEl = el("hero-readout-desc");
    const linkEl = el("hero-readout-link");

    function highlightNode(key) {
      const meta = HERO_NODES[key] || HERO_NODES.core;
      if (tagEl) tagEl.textContent = meta.tag;
      if (descEl) descEl.textContent = meta.desc;
      if (linkEl) {
        linkEl.textContent = meta.linkText;
        linkEl.setAttribute("href", meta.href);
      }

      for (const n of nodes) {
        const nk = n.dataset.node;
        n.classList.toggle("is-selected", nk === key);
        n.classList.toggle("is-dimmed", key !== "core" && nk !== key && nk !== "core");
      }

      for (const l of links) {
        const pair = (l.dataset.link || "").split(" ");
        const active = key === "core" ? pair.includes("core") : pair.includes(key);
        l.classList.toggle("is-active", key !== "core" && active);
        l.classList.toggle("is-dimmed", key !== "core" && !active);
      }
    }

    for (const n of nodes) {
      const key = n.dataset.node || "core";
      n.addEventListener("mouseenter", () => highlightNode(key));
      n.addEventListener("focus", () => highlightNode(key));
      n.addEventListener("click", () => highlightNode(key));
      n.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          highlightNode(key);
        }
      });
    }

    svg.addEventListener("mouseleave", () => highlightNode("core"));
  }

  // ---------------------------------------------------------------------------
  // 3. Interactive Product Showcase (Explore / Analyze / Understand)
  // ---------------------------------------------------------------------------
  const SAMPLE_EXPLORE_FILES = {
    "src/core/auth.py": {
      layer: "Domain · High fan-in",
      code:
        "1  def verify_session(token: str) -> Session:\n" +
        "2      parsed = decode_token(token)\n" +
        "3      if not parsed or parsed.expired:\n" +
        "4          raise AuthError('Invalid session')\n" +
        "5      return load_session(parsed.subject_id)\n",
    },
    "src/api/routes.py": {
      layer: "Entry Point · HTTP Routes",
      code:
        "1  @router.get('/projects/{project_id}')\n" +
        "2  def get_project(project_id: str, token: str):\n" +
        "3      session = verify_session(token)\n" +
        "4      return project_service.describe(session, project_id)\n",
    },
    "src/store/sqlite.py": {
      layer: "Persistence · Local Index",
      code:
        "1  def load_project_snapshot(conn, project_id: str):\n" +
        "2      return conn.execute(\n" +
        "3          'SELECT id, root_name, files_count FROM snapshots WHERE id = ?',\n" +
        "4          (project_id,),\n" +
        "5      ).fetchone()\n",
    },
  };

  const SAMPLE_IMPACT_ROWS = [
    {
      file: "src/core/auth.py",
      risk: "High",
      tierCls: "tier-high",
      callers: "14 files across 3 hops",
      docStatus: "1 documentation page affected",
      affected: "src/api/routes.py -> verify_session(), src/cli/commands.py -> run_auth()",
    },
    {
      file: "src/api/routes.py",
      risk: "Medium",
      tierCls: "tier-med",
      callers: "6 files across 2 hops",
      docStatus: "Up to date",
      affected: "src/web/client.ts -> fetchProject(), tests/api_test.py",
    },
    {
      file: "src/store/sqlite.py",
      risk: "High",
      tierCls: "tier-high",
      callers: "11 files across 3 hops",
      docStatus: "Up to date",
      affected: "src/core/project.py -> open_workspace(), src/api/routes.py",
    },
  ];

  function initShowcase() {
    const stage = el("showcase-stage");
    const crumb = el("preview-breadcrumb");
    const cta = el("preview-studio-cta");
    const tabs = Array.from(document.querySelectorAll(".pillar-tab[data-pillar]"));
    if (!stage || !tabs.length) return;

    let activePillar = "explore";
    let selectedFile = "src/core/auth.py";
    let selectedImpactIdx = 0;
    let understandMode = "docs";

    function renderExplore() {
      const split = make("div", { cls: "stage-split" });
      const sidebar = make("aside", { cls: "stage-sidebar" });
      sidebar.appendChild(make("span", { cls: "stage-sec-label", text: "Repository Files" }));

      for (const fpath of Object.keys(SAMPLE_EXPLORE_FILES)) {
        const fb = make("button", {
          cls: `stage-file-btn${fpath === selectedFile ? " active" : ""}`,
          type: "button",
          text: fpath,
        });
        fb.addEventListener("click", () => {
          selectedFile = fpath;
          render();
        });
        sidebar.appendChild(fb);
      }

      const main = make("div", { cls: "stage-main-card" });
      const layers = make("div", { cls: "stage-layers-row" });
      for (const [title, desc] of [
        ["API Layer", "Entry routes & CLI handlers"],
        ["Domain Logic", "Core workflows & validation"],
        ["Storage", "Local index & repositories"],
      ]) {
        const card = make("div", { cls: "layer-chip-card" });
        card.append(make("strong", { text: title }), make("span", { text: desc }));
        layers.appendChild(card);
      }

      const current = SAMPLE_EXPLORE_FILES[selectedFile];
      const note = make("div", { cls: "search-hit-meta", text: `${selectedFile} · ${current.layer}` });
      const pre = make("pre", { cls: "mini-pre", text: current.code });

      main.append(layers, note, pre);
      split.append(sidebar, main);
      stage.appendChild(split);
    }

    function renderAnalyze() {
      const metrics = make("div", { cls: "impact-cards-row" });
      const row = SAMPLE_IMPACT_ROWS[selectedImpactIdx] || SAMPLE_IMPACT_ROWS[0];
      for (const [lbl, val] of [
        ["Selected File", row.file],
        ["Downstream Impact", row.callers],
        ["Documentation Sync", row.docStatus],
      ]) {
        const box = make("div", { cls: "impact-stat-box" });
        box.append(make("small", { text: lbl }), make("strong", { text: val }));
        metrics.appendChild(box);
      }
      stage.appendChild(metrics);

      const tbl = make("table", { cls: "stage-table" });
      const thead = make("thead");
      const hr = make("tr");
      for (const h of ["High-Risk File", "Risk", "Downstream Reach", "Documentation"]) {
        hr.appendChild(make("th", { text: h }));
      }
      thead.appendChild(hr);
      tbl.appendChild(thead);

      const tbody = make("tbody");
      SAMPLE_IMPACT_ROWS.forEach((item, idx) => {
        const tr = make("tr", {
          cls: `is-interactive${idx === selectedImpactIdx ? " is-selected" : ""}`,
        });
        tr.appendChild(make("td", { text: item.file }));
        const riskTd = make("td");
        riskTd.appendChild(make("span", { cls: `tier-pill ${item.tierCls}`, text: item.risk }));
        tr.append(riskTd, make("td", { text: item.callers }), make("td", { text: item.docStatus }));
        tr.addEventListener("click", () => {
          selectedImpactIdx = idx;
          render();
        });
        tbody.appendChild(tr);
      });
      tbl.appendChild(tbody);
      stage.appendChild(tbl);

      const trail = make("pre", {
        cls: "mini-pre",
        text: `Downstream callers of ${row.file}:\n  -> ${row.affected}`,
      });
      trail.style.marginTop = "0.85rem";
      stage.appendChild(trail);
    }

    function renderUnderstand() {
      const subbar = make("div", { cls: "understand-subbar" });
      const btnDocs = make("button", {
        cls: `subbar-btn${understandMode === "docs" ? " active" : ""}`,
        type: "button",
        text: "Repository Documentation",
      });
      const btnSearch = make("button", {
        cls: `subbar-btn${understandMode === "search" ? " active" : ""}`,
        type: "button",
        text: "Intelligent Code Search",
      });
      btnDocs.addEventListener("click", () => {
        understandMode = "docs";
        render();
      });
      btnSearch.addEventListener("click", () => {
        understandMode = "search";
        render();
      });
      subbar.append(btnDocs, btnSearch);
      stage.appendChild(subbar);

      if (understandMode === "docs") {
        stage.appendChild(
          make("pre", {
            cls: "mini-pre",
            text:
              "# Sample Repository — Module Overview\n\n" +
              "## Purpose\n" +
              "Authenticates workspace requests, resolves snapshots, and routes reads.\n\n" +
              "## Key Entry Points\n" +
              "- get_project() in src/api/routes.py:2 -> calls verify_session()\n" +
              "- load_project_snapshot() in src/store/sqlite.py:1\n\n" +
              "## Impact Note\n" +
              "Changing verify_session() affects 14 downstream files across CLI and API.",
          })
        );
      } else {
        for (const hit of [
          {
            sym: "verify_session(token: str)",
            loc: "src/core/auth.py:1-5 · Exact symbol + caller boost",
            snip: "Decodes token claims, enforces expiration checks, and loads the user session.",
          },
          {
            sym: "get_project(project_id: str, token: str)",
            loc: "src/api/routes.py:1-4 · Route handler caller",
            snip: "Validates incoming requests with verify_session() before returning project summary.",
          },
        ]) {
          const card = make("div", { cls: "search-hit-card" });
          const head = make("div", { cls: "search-hit-head" });
          head.append(make("code", { text: hit.sym }), make("span", { cls: "search-hit-meta", text: hit.loc }));
          card.append(head, make("span", { cls: "search-hit-meta", text: hit.snip }));
          stage.appendChild(card);
        }
      }
    }

    function render() {
      clear(stage);
      for (const t of tabs) {
        const active = t.dataset.pillar === activePillar;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", active ? "true" : "false");
      }

      if (activePillar === "explore") {
        if (crumb) crumb.textContent = "Sample Repo · Explore / Architecture & Source";
        if (cta) {
          cta.textContent = "Open Explore in Studio ->";
          cta.setAttribute("href", "/app?demo=1&tab=arch");
        }
        renderExplore();
      } else if (activePillar === "analyze") {
        if (crumb) crumb.textContent = "Sample Repo · Analyze / Change Impact";
        if (cta) {
          cta.textContent = "Open Impact Analysis ->";
          cta.setAttribute("href", "/app?demo=1&tab=impact");
        }
        renderAnalyze();
      } else {
        if (crumb) crumb.textContent = "Sample Repo · Understand / Docs & Search";
        if (cta) {
          cta.textContent = "Open Docs & Search ->";
          cta.setAttribute("href", understandMode === "search" ? "/app?demo=1&tab=search-rag" : "/app?demo=1&tab=wiki");
        }
        renderUnderstand();
      }
    }

    for (const t of tabs) {
      t.addEventListener("click", () => {
        activePillar = t.dataset.pillar || "explore";
        render();
      });
    }

    render();
  }

  // ---------------------------------------------------------------------------
  // 4. Local Running Project Detection Pill
  // ---------------------------------------------------------------------------
  async function probeActiveStudioProject() {
    const pill = el("hero-active-studio-pill");
    if (!pill) return;
    try {
      const res = await fetch("/api/v1/projects", { headers: { Accept: "application/json" } });
      if (!res.ok) return;
      const data = await res.json();
      const ready = (data.projects || []).filter((p) => p.status === "ready");
      if (!ready.length) return;
      const first = ready[0];
      const pid = first.id || first.project_id;
      if (!pid) return;
      pill.textContent = `Active locally: ${first.name} (${first.files_count || 0} files) · Resume in Studio ->`;
      pill.setAttribute("href", `/app?project=${encodeURIComponent(pid)}`);
      pill.classList.remove("hidden");
    } catch (_err) {
      /* Safe silent fallback if server has no active projects yet */
    }
  }

  window.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initMobileNav();
    initRevealsAndSpy();
    initHeroInteractive();
    initShowcase();
    probeActiveStudioProject();
  });
})();
