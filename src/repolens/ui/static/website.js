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

  // Safe DOM-based Python/Code syntax highlighter (DOM API only)
  function buildHighlightedPre(lines) {
    const pre = make("pre", { cls: "mini-pre" });
    const kwRe = /\b(def|return|if|not|raise|import|from|class|for|in|as)\b/g;
    const strRe = /('[^']*'|"[^"]*")/g;

    lines.forEach((lineText, idx) => {
      const ln = make("span", { cls: "tok-ln", text: String(idx + 1).padStart(2, " ") });
      pre.appendChild(ln);

      if (lineText.trim().startsWith("#") || lineText.trim().startsWith("@")) {
        pre.appendChild(make("span", { cls: lineText.trim().startsWith("#") ? "tok-cmt" : "tok-ty", text: lineText }));
      } else {
        // Split cleanly by strings first, then keywords inside non-string chunks
        const parts = lineText.split(strRe);
        for (const part of parts) {
          if (!part) continue;
          if ((part.startsWith("'") && part.endsWith("'")) || (part.startsWith('"') && part.endsWith('"'))) {
            pre.appendChild(make("span", { cls: "tok-str", text: part }));
          } else {
            let last = 0;
            kwRe.lastIndex = 0;
            let m;
            while ((m = kwRe.exec(part)) !== null) {
              if (m.index > last) pre.appendChild(document.createTextNode(part.slice(last, m.index)));
              pre.appendChild(make("span", { cls: "tok-kw", text: m[0] }));
              last = m.index + m[0].length;
            }
            if (last < part.length) pre.appendChild(document.createTextNode(part.slice(last)));
          }
        }
      }
      if (idx < lines.length - 1) pre.appendChild(document.createTextNode("\n"));
    });
    return pre;
  }

  // ---------------------------------------------------------------------------
  // 1. Unified Theme & Navigation + Stepper Scroll Animation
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
    const steps = document.querySelectorAll(".stepper-step");
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    if (reduced || typeof IntersectionObserver !== "function") {
      for (const r of reveals) r.classList.add("is-visible");
      for (const s of steps) s.classList.add("is-step-visible");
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

      const stepObs = new IntersectionObserver(
        (entries) => {
          for (const e of entries) {
            if (e.isIntersecting) {
              for (const s of steps) s.classList.add("is-step-visible");
              stepObs.disconnect();
              break;
            }
          }
        },
        { threshold: 0.15 }
      );
      const stepper = el("how-stepper");
      if (stepper) stepObs.observe(stepper);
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
  // 2. Hero Interactive System Map
  // ---------------------------------------------------------------------------
  const HERO_NODES = {
    core: {
      tag: "Connected Map",
      desc: "Every module, symbol, dependency, doc, and risk signal linked from one local map.",
      href: "/app?demo=1",
      linkText: "Try Demo ->",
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

    let pinned = "core";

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
      n.addEventListener("click", () => {
        pinned = key;
        highlightNode(key);
      });
      n.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          pinned = key;
          highlightNode(key);
        }
      });
    }

    svg.addEventListener("mouseleave", () => highlightNode(pinned));
  }

  // ---------------------------------------------------------------------------
  // 3. Problem Section Interactive Convergence Diagram
  // ---------------------------------------------------------------------------
  function initProblemInteractive() {
    const cards = Array.from(document.querySelectorAll(".problem-item[data-problem]"));
    const svg = el("convergence-svg");
    if (!cards.length || !svg) return;

    const frags = Array.from(svg.querySelectorAll(".frag-group[data-frag]"));
    const paths = Array.from(svg.querySelectorAll("[data-frag-path]"));
    const chips = Array.from(svg.querySelectorAll("[data-out]"));

    function setFocus(key) {
      for (const c of cards) c.classList.toggle("is-active", Boolean(key && c.dataset.problem === key));
      for (const f of frags) {
        f.classList.toggle("is-active", Boolean(key && f.dataset.frag === key));
        f.classList.toggle("is-dimmed", Boolean(key && f.dataset.frag !== key));
      }
      for (const p of paths) {
        p.classList.toggle("is-active", Boolean(key && p.dataset.fragPath === key));
        p.classList.toggle("is-dimmed", Boolean(key && p.dataset.fragPath !== key));
      }
      for (const ch of chips) {
        const outs = (ch.dataset.out || "").split(" ");
        ch.classList.toggle("is-active", Boolean(key && outs.includes(key)));
      }
    }

    for (const card of cards) {
      const key = card.dataset.problem || "";
      card.addEventListener("mouseenter", () => setFocus(key));
      card.addEventListener("focus", () => setFocus(key));
      card.addEventListener("click", () => setFocus(key));
      card.addEventListener("mouseleave", () => setFocus(""));
      card.addEventListener("blur", () => setFocus(""));
    }
  }

  // ---------------------------------------------------------------------------
  // 4. Interactive Product Showcase (Explore / Analyze / Understand)
  // ---------------------------------------------------------------------------
  const SAMPLE_EXPLORE_FILES = {
    "src/core/auth.py": {
      layer: "Domain",
      badge: "High fan-in · 14 callers",
      lines: [
        "def verify_session(token: str) -> Session:",
        "    parsed = decode_token(token)",
        "    if not parsed or parsed.expired:",
        "        raise AuthError('Invalid session')",
        "    return load_session(parsed.subject_id)",
      ],
    },
    "src/api/routes.py": {
      layer: "Entry Point",
      badge: "HTTP Route · 6 callers",
      lines: [
        "@router.get('/projects/{project_id}')",
        "def get_project(project_id: str, token: str):",
        "    session = verify_session(token)",
        "    return project_service.describe(session, project_id)",
      ],
    },
    "src/store/sqlite.py": {
      layer: "Persistence",
      badge: "High fan-in · 11 callers",
      lines: [
        "def load_project_snapshot(conn, project_id: str):",
        "    # Read immutable snapshot metadata",
        "    return conn.execute(",
        "        'SELECT id, root_name FROM snapshots WHERE id = ?', (project_id,)",
        "    ).fetchone()",
      ],
    },
  };

  const SAMPLE_IMPACT_ROWS = [
    {
      file: "src/core/auth.py",
      risk: "High",
      tierCls: "tier-high",
      callers: "14 files across 3 hops",
      docStatus: "1 outdated doc page",
      hop1: ["src/api/routes.py", "src/cli/auth.py"],
      hop2: ["tests/api_test.py", "src/web/client.ts"],
    },
    {
      file: "src/store/sqlite.py",
      risk: "High",
      tierCls: "tier-high",
      callers: "11 files across 3 hops",
      docStatus: "Up to date",
      hop1: ["src/core/auth.py", "src/core/project.py"],
      hop2: ["src/api/routes.py", "tests/store_test.py"],
    },
    {
      file: "src/api/routes.py",
      risk: "Medium",
      tierCls: "tier-med",
      callers: "6 files across 2 hops",
      docStatus: "Up to date",
      hop1: ["src/web/client.ts", "tests/api_test.py"],
      hop2: ["docs/api_overview.md"],
    },
  ];

  function makeImpactMiniSvg(row) {
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 560 118");
    svg.setAttribute("class", "impact-svg");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", `k-hop impact graph for ${row.file}`);

    const addEl = (tag, attrs, text) => {
      const node = document.createElementNS(svgNS, tag);
      for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
      if (text !== undefined) node.textContent = text;
      svg.appendChild(node);
      return node;
    };

    addEl("text", { x: 86, y: 16, "text-anchor": "middle", class: "imp-hop-lbl" }, "TARGET");
    addEl("text", { x: 280, y: 16, "text-anchor": "middle", class: "imp-hop-lbl" }, "HOP 1 CALLERS");
    addEl("text", { x: 472, y: 16, "text-anchor": "middle", class: "imp-hop-lbl" }, "HOP 2 REACH");

    // Edges
    addEl("path", { d: "M158 64 C185 64 185 42 208 42", class: "imp-edge" });
    addEl("path", { d: "M158 64 C185 64 185 88 208 88", class: "imp-edge" });
    addEl("path", { d: "M352 42 C376 42 376 42 398 42", class: "imp-edge" });
    addEl("path", { d: "M352 88 C376 88 376 88 398 88", class: "imp-edge" });

    // Target Box
    addEl("rect", { x: 14, y: 46, width: 144, height: 36, rx: 7, class: "imp-node imp-node-target" });
    addEl("text", { x: 86, y: 68, "text-anchor": "middle", class: "imp-lbl" }, row.file);

    // Hop 1 Boxes
    addEl("rect", { x: 208, y: 26, width: 144, height: 32, rx: 7, class: "imp-node" });
    addEl("text", { x: 280, y: 46, "text-anchor": "middle", class: "imp-lbl" }, row.hop1[0] || "caller_1");
    addEl("rect", { x: 208, y: 70, width: 144, height: 32, rx: 7, class: "imp-node" });
    addEl("text", { x: 280, y: 90, "text-anchor": "middle", class: "imp-lbl" }, row.hop1[1] || "caller_2");

    // Hop 2 Boxes
    addEl("rect", { x: 398, y: 26, width: 148, height: 32, rx: 7, class: "imp-node" });
    addEl("text", { x: 472, y: 46, "text-anchor": "middle", class: "imp-lbl" }, row.hop2[0] || "test_suite");
    if (row.hop2[1]) {
      addEl("rect", { x: 398, y: 70, width: 148, height: 32, rx: 7, class: "imp-node" });
      addEl("text", { x: 472, y: 90, "text-anchor": "middle", class: "imp-lbl" }, row.hop2[1]);
    }
    return svg;
  }

  function initShowcase() {
    const stage = el("showcase-stage");
    const crumb = el("preview-breadcrumb");
    const cta = el("preview-studio-cta");
    const tabs = Array.from(document.querySelectorAll(".pillar-tab[data-pillar]"));
    if (!stage || !tabs.length) return;

    let activePillar = "explore";
    let selectedFile = "src/core/auth.py";
    let selectedImpactIdx = 0;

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
        ["API Layer", "Routes & CLI handlers"],
        ["Domain Logic", "Validation & core flows"],
        ["Storage", "SQLite snapshot index"],
      ]) {
        const card = make("div", { cls: "layer-chip-card" });
        card.append(make("strong", { text: title }), make("span", { text: desc }));
        layers.appendChild(card);
      }

      const current = SAMPLE_EXPLORE_FILES[selectedFile];
      const hdr = make("div", { cls: "code-header-bar" });
      hdr.append(
        make("span", { cls: "search-hit-meta", text: `${selectedFile} · ${current.layer}` }),
        make("span", { cls: "badge-fanin", text: current.badge })
      );

      main.append(layers, hdr, buildHighlightedPre(current.lines));
      split.append(sidebar, main);
      stage.appendChild(split);
    }

    function renderAnalyze() {
      const row = SAMPLE_IMPACT_ROWS[selectedImpactIdx] || SAMPLE_IMPACT_ROWS[0];
      const metrics = make("div", { cls: "impact-cards-row" });
      for (const [lbl, val] of [
        ["Target File", row.file],
        ["Change Reach", row.callers],
        ["Docs Status", row.docStatus],
      ]) {
        const box = make("div", { cls: "impact-stat-box" });
        box.append(make("small", { text: lbl }), make("strong", { text: val }));
        metrics.appendChild(box);
      }
      stage.appendChild(metrics);

      const graphBox = make("div", { cls: "impact-graph-wrap" });
      graphBox.appendChild(makeImpactMiniSvg(row));
      stage.appendChild(graphBox);

      const tbl = make("table", { cls: "stage-table" });
      const thead = make("thead");
      const hr = make("tr");
      for (const h of ["High-Risk File", "Risk", "Downstream Reach", "Docs"]) {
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
    }

    function renderUnderstand() {
      const grid = make("div", { cls: "understand-grid" });

      // Left: Code Search Results with Evidence Snippets
      const left = make("div");
      left.appendChild(make("span", { cls: "stage-sec-label", text: "Intelligent Code Search · Query: 'verify session'" }));
      for (const hit of [
        {
          sym: "verify_session(token: str)",
          loc: "src/core/auth.py:1-5",
          snip: "Decodes token claims, checks expiration, and loads active session.",
          pills: ["Exact: 30.0", "BM25F: 4.18", "1-Hop: 0.91"],
        },
        {
          sym: "get_project(project_id: str)",
          loc: "src/api/routes.py:1-4",
          snip: "Calls verify_session(token) before returning project summary.",
          pills: ["1-Hop Caller", "BM25F: 2.04"],
        },
      ]) {
        const card = make("div", { cls: "search-hit-card" });
        const head = make("div", { cls: "search-hit-head" });
        head.append(make("code", { text: hit.sym }), make("span", { cls: "search-hit-meta", text: hit.loc }));
        card.append(head, make("div", { cls: "search-hit-meta", text: hit.snip }));
        const pr = make("div", { cls: "score-pills" });
        for (const p of hit.pills) pr.appendChild(make("span", { cls: "score-pill", text: p }));
        card.appendChild(pr);
        left.appendChild(card);
      }

      // Right: Linked Repository Documentation
      const right = make("div");
      right.appendChild(make("span", { cls: "stage-sec-label", text: "Linked Repository Documentation" }));
      right.appendChild(
        buildHighlightedPre([
          "# Module: src/core/auth.py",
          "# Dependency Order #2 (after store/sqlite)",
          "def verify_session(token):",
          "    # Called by api/routes.py:get_project",
          "    return '14 downstream callers verified'",
        ])
      );

      grid.append(left, right);
      stage.appendChild(grid);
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
          cta.textContent = "Open Studio ->";
          cta.setAttribute("href", "/app?demo=1&tab=arch");
        }
        renderExplore();
      } else if (activePillar === "analyze") {
        if (crumb) crumb.textContent = "Sample Repo · Analyze / Change Impact";
        if (cta) {
          cta.textContent = "Open Studio ->";
          cta.setAttribute("href", "/app?demo=1&tab=impact");
        }
        renderAnalyze();
      } else {
        if (crumb) crumb.textContent = "Sample Repo · Understand / Search & Docs";
        if (cta) {
          cta.textContent = "Open Studio ->";
          cta.setAttribute("href", "/app?demo=1&tab=wiki");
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
  // 5. Subtle Local Project Pill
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
      pill.textContent = `Active locally: ${first.name} (${first.files_count || 0} files) · Resume ->`;
      pill.setAttribute("href", `/app?project=${encodeURIComponent(pid)}`);
      pill.classList.remove("hidden");
    } catch (_err) {
      /* Silent fallback if no indexed projects exist */
    }
  }

  window.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initMobileNav();
    initRevealsAndSpy();
    initHeroInteractive();
    initProblemInteractive();
    initShowcase();
    probeActiveStudioProject();
  });
})();
