/* Offline zero-CDN SVG Neighbourhood Graph Renderer + Fullscreen Lightbox (DOM API only) */
(function () {
  "use strict";

  const KIND_COLORS = {
    calls: "#58a6ff",
    imports: "#2dd4bf",
    inherits: "#a78bfa",
    implements: "#c084fc",
    tests: "#4ade80",
    references: "#94a3b8",
  };

  function statusDash(status) {
    if (status === "resolved") return "";
    if (status === "ambiguous") return "6,4";
    return "2,4";
  }

  // Shared full-screen pan & zoom SVG lightbox
  const lbState = { scale: 1, tx: 0, ty: 0, width: 960, height: 600, wired: false };

  function applyLbTransform() {
    const stage = document.getElementById("lightbox-stage");
    if (stage) {
      stage.style.transform = `translate(${lbState.tx.toFixed(1)}px, ${lbState.ty.toFixed(1)}px) scale(${lbState.scale.toFixed(3)})`;
    }
  }

  function fitLightbox() {
    const canvas = document.getElementById("lightbox-canvas");
    if (!canvas) return;
    const cw = canvas.clientWidth || 960;
    const ch = canvas.clientHeight || 600;
    const fit = Math.min((cw * 0.9) / lbState.width, (ch * 0.86) / lbState.height);
    lbState.scale = Math.min(Math.max(fit, 0.2), 6);
    lbState.tx = (cw - lbState.width * lbState.scale) / 2;
    lbState.ty = (ch - lbState.height * lbState.scale) / 2;
    applyLbTransform();
  }

  function zoomLightboxAt(x, y, factor) {
    const next = Math.min(Math.max(lbState.scale * factor, 0.15), 10);
    const applied = next / lbState.scale;
    lbState.tx = x - (x - lbState.tx) * applied;
    lbState.ty = y - (y - lbState.ty) * applied;
    lbState.scale = next;
    applyLbTransform();
  }

  function closeLightbox() {
    const lb = document.getElementById("svg-lightbox");
    const stage = document.getElementById("lightbox-stage");
    if (lb) lb.classList.add("hidden");
    if (stage) stage.textContent = "";
    document.body.style.overflow = "";
  }

  function wireLightboxOnce() {
    if (lbState.wired) return;
    lbState.wired = true;
    const lb = document.getElementById("svg-lightbox");
    const canvas = document.getElementById("lightbox-canvas");
    if (!lb || !canvas) return;

    document.getElementById("btn-lb-in")?.addEventListener("click", () => {
      zoomLightboxAt((canvas.clientWidth || 800) / 2, (canvas.clientHeight || 600) / 2, 1.3);
    });
    document.getElementById("btn-lb-out")?.addEventListener("click", () => {
      zoomLightboxAt((canvas.clientWidth || 800) / 2, (canvas.clientHeight || 600) / 2, 1 / 1.3);
    });
    document.getElementById("btn-lb-fit")?.addEventListener("click", fitLightbox);
    document.getElementById("btn-lb-close")?.addEventListener("click", closeLightbox);

    canvas.addEventListener(
      "wheel",
      (ev) => {
        ev.preventDefault();
        const rect = canvas.getBoundingClientRect();
        zoomLightboxAt(ev.clientX - rect.left, ev.clientY - rect.top, ev.deltaY < 0 ? 1.15 : 1 / 1.15);
      },
      { passive: false }
    );

    let dragging = false;
    let lx = 0;
    let ly = 0;
    canvas.addEventListener("mousedown", (ev) => {
      dragging = true;
      lx = ev.clientX;
      ly = ev.clientY;
      canvas.classList.add("dragging");
    });
    window.addEventListener("mousemove", (ev) => {
      if (!dragging) return;
      lbState.tx += ev.clientX - lx;
      lbState.ty += ev.clientY - ly;
      lx = ev.clientX;
      ly = ev.clientY;
      applyLbTransform();
    });
    window.addEventListener("mouseup", () => {
      if (dragging) {
        dragging = false;
        canvas.classList.remove("dragging");
      }
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && !lb.classList.contains("hidden")) {
        closeLightbox();
      }
    });
  }

  function openSvgLightbox(svgNode) {
    if (!svgNode) return;
    wireLightboxOnce();
    const lb = document.getElementById("svg-lightbox");
    const stage = document.getElementById("lightbox-stage");
    if (!lb || !stage) return;

    stage.textContent = "";
    const clone = svgNode.cloneNode(true);
    let w = 960;
    let h = 600;
    const vb = clone.viewBox && clone.viewBox.baseVal;
    if (vb && vb.width && vb.height) {
      w = vb.width;
      h = vb.height;
    }
    clone.style.maxWidth = "none";
    clone.style.width = `${w}px`;
    clone.style.height = `${h}px`;
    clone.setAttribute("width", String(w));
    clone.setAttribute("height", String(h));
    stage.style.width = `${w}px`;
    stage.style.height = `${h}px`;
    stage.appendChild(clone);

    lbState.width = w;
    lbState.height = h;
    lb.classList.remove("hidden");
    document.body.style.overflow = "hidden";
    fitLightbox();
  }

  function renderNeighbourhoodGraph(container, tableContainer, data, onSelectNode) {
    container.textContent = "";
    tableContainer.textContent = "";
    const allNodes = data.nodes || [];
    const allEdges = data.edges || [];
    if (!allNodes.length) {
      const p = document.createElement("p");
      p.textContent = "Select a file/symbol from Explorer or search above to render its dependency neighbourhood.";
      p.className = "small-note";
      container.appendChild(p);
      return;
    }

    const center = allNodes.find((n) => n.is_center) || allNodes[0];
    const directIds = new Set();
    for (const e of allEdges) {
      if (e.src === center.id) directIds.add(e.dst);
      if (e.dst === center.id) directIds.add(e.src);
    }
    // Keep inner ring readable (max 16 nodes); place additional / 2-hop+ nodes on outer ring
    const ring1 = allNodes.filter((n) => n.id !== center.id && directIds.has(n.id)).slice(0, 16);
    const r1Set = new Set(ring1.map((n) => n.id));
    const ring2 = allNodes
      .filter((n) => n.id !== center.id && !r1Set.has(n.id))
      .slice(0, Math.max(0, 64 - ring1.length));
    const nodes = [center, ...ring1, ...ring2];
    const keptIds = new Set(nodes.map((n) => n.id));
    const edges = allEdges.filter((e) => keptIds.has(e.src) && keptIds.has(e.dst));

    const W = 1040;
    const H = 680;
    const cx = W / 2;
    const cy = H / 2;
    const pos = {};
    pos[center.id] = { x: cx, y: cy };

    const r1RadiusX = W * 0.24;
    const r1RadiusY = H * 0.25;
    ring1.forEach((n, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(1, ring1.length) - Math.PI / 2;
      pos[n.id] = { x: cx + r1RadiusX * Math.cos(angle), y: cy + r1RadiusY * Math.sin(angle) };
    });

    const r2RadiusX = W * 0.42;
    const r2RadiusY = H * 0.41;
    ring2.forEach((n, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(1, ring2.length) - Math.PI / 4;
      pos[n.id] = { x: cx + r2RadiusX * Math.cos(angle), y: cy + r2RadiusY * Math.sin(angle) };
    });

    let scale = 1.0;
    let tx = 0;
    let ty = 0;
    const zoomBar = document.createElement("div");
    zoomBar.className = "graph-zoom-bar";
    const btnIn = document.createElement("button");
    btnIn.type = "button";
    btnIn.className = "btn-secondary btn-compact";
    btnIn.textContent = "Zoom +";
    const btnOut = document.createElement("button");
    btnOut.type = "button";
    btnOut.className = "btn-secondary btn-compact";
    btnOut.textContent = "Zoom −";
    const btnReset = document.createElement("button");
    btnReset.type = "button";
    btnReset.className = "btn-secondary btn-compact";
    btnReset.textContent = "Reset";
    const infoSpan = document.createElement("span");
    infoSpan.className = "small-note";
    infoSpan.textContent = `${nodes.length}/${allNodes.length} nodes · ${edges.length} edges`;
    zoomBar.append(btnIn, btnOut, btnReset, infoSpan);

    for (const k of Object.keys(KIND_COLORS)) {
      const pill = document.createElement("span");
      pill.className = "pill pill-muted";
      const dot = document.createElement("span");
      dot.className = `legend-dot legend-dot-${k}`;
      const lbl = document.createTextNode(k);
      pill.append(dot, lbl);
      zoomBar.appendChild(pill);
    }
    container.appendChild(zoomBar);

    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", "480");
    svg.className.baseVal = "repolens-diag-svg";
    svg.style.background = "var(--surface-card)";
    svg.style.cursor = "grab";

    const defs = document.createElementNS(ns, "defs");
    const marker = document.createElementNS(ns, "marker");
    marker.setAttribute("id", "arrow");
    marker.setAttribute("viewBox", "0 0 10 10");
    marker.setAttribute("refX", "16");
    marker.setAttribute("refY", "5");
    marker.setAttribute("markerWidth", "6");
    marker.setAttribute("markerHeight", "6");
    marker.setAttribute("orient", "auto-start-reverse");
    const mpath = document.createElementNS(ns, "path");
    mpath.setAttribute("d", "M 0 1 L 10 5 L 0 9 z");
    mpath.setAttribute("fill", "#64748b");
    marker.appendChild(mpath);
    defs.appendChild(marker);
    svg.appendChild(defs);

    const viewport = document.createElementNS(ns, "g");
    const applyTransform = () => {
      viewport.setAttribute("transform", `translate(${tx.toFixed(1)},${ty.toFixed(1)}) scale(${scale.toFixed(3)})`);
    };
    btnIn.addEventListener("click", () => {
      scale = Math.min(4.0, scale * 1.25);
      applyTransform();
    });
    btnOut.addEventListener("click", () => {
      scale = Math.max(0.35, scale / 1.25);
      applyTransform();
    });
    btnReset.addEventListener("click", () => {
      scale = 1.0;
      tx = 0;
      ty = 0;
      applyTransform();
    });
    svg.addEventListener(
      "wheel",
      (ev) => {
        ev.preventDefault();
        scale = ev.deltaY < 0 ? Math.min(4.0, scale * 1.12) : Math.max(0.35, scale / 1.12);
        applyTransform();
      },
      { passive: false }
    );
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    svg.addEventListener("mousedown", (ev) => {
      dragging = true;
      lastX = ev.clientX;
      lastY = ev.clientY;
      svg.style.cursor = "grabbing";
    });
    window.addEventListener("mousemove", (ev) => {
      if (!dragging) return;
      tx += ev.clientX - lastX;
      ty += ev.clientY - lastY;
      lastX = ev.clientX;
      lastY = ev.clientY;
      applyTransform();
    });
    window.addEventListener("mouseup", () => {
      if (dragging) {
        dragging = false;
        svg.style.cursor = "grab";
      }
    });

    const nodesById = new Map(nodes.map((n) => [n.id, n]));

    // Deduplicate visual lines cleanly by src->dst+kind
    const edgeSeen = new Set();
    for (const e of edges) {
      const a = pos[e.src];
      const b = pos[e.dst];
      if (!a || !b) continue;
      const ekey = `${e.src}|${e.dst}|${e.kind}`;
      if (edgeSeen.has(ekey)) continue;
      edgeSeen.add(ekey);

      const line = document.createElementNS(ns, "line");
      line.setAttribute("x1", a.x.toFixed(1));
      line.setAttribute("y1", a.y.toFixed(1));
      line.setAttribute("x2", b.x.toFixed(1));
      line.setAttribute("y2", b.y.toFixed(1));
      line.setAttribute("stroke", KIND_COLORS[e.kind] || "#475569");
      line.setAttribute("stroke-opacity", "0.68");
      line.setAttribute("stroke-width", e.status === "resolved" ? "1.8" : "1.2");
      const dash = statusDash(e.status);
      if (dash) line.setAttribute("stroke-dasharray", dash);
      line.setAttribute("marker-end", "url(#arrow)");
      const title = document.createElementNS(ns, "title");
      title.textContent = `${e.kind} (${e.status}, ${e.method || "n/a"}, conf=${e.confidence})`;
      line.appendChild(title);
      viewport.appendChild(line);
    }

    for (const n of nodes) {
      const p = pos[n.id];
      const g = document.createElementNS(ns, "g");
      g.style.cursor = "pointer";
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "button");
      g.setAttribute("aria-label", `${n.kind} ${n.qualified_name}`);

      const circ = document.createElementNS(ns, "circle");
      circ.setAttribute("cx", p.x.toFixed(1));
      circ.setAttribute("cy", p.y.toFixed(1));
      circ.setAttribute("r", n.id === center.id ? "15" : "9");
      circ.setAttribute("fill", n.id === center.id ? "var(--brand-primary)" : "var(--surface-elevated)");
      circ.setAttribute("stroke", "var(--brand-primary)");
      circ.setAttribute("stroke-width", "2");
      g.appendChild(circ);

      const lblText = (n.label || n.qualified_name || "").slice(0, 22);
      const pill = document.createElementNS(ns, "rect");
      const pw = Math.max(48, lblText.length * 6.5 + 12);
      pill.setAttribute("x", (p.x - pw / 2).toFixed(1));
      pill.setAttribute("y", (p.y + 13).toFixed(1));
      pill.setAttribute("width", pw.toFixed(1));
      pill.setAttribute("height", "17");
      pill.setAttribute("rx", "5");
      pill.setAttribute("fill", "var(--surface-card)");
      pill.setAttribute("fill-opacity", "0.94");
      pill.setAttribute("stroke", "var(--border-strong)");
      pill.setAttribute("stroke-width", "1");
      g.appendChild(pill);

      const txt = document.createElementNS(ns, "text");
      txt.setAttribute("x", p.x.toFixed(1));
      txt.setAttribute("y", (p.y + 25).toFixed(1));
      txt.setAttribute("text-anchor", "middle");
      txt.setAttribute("font-family", "ui-monospace,monospace");
      txt.setAttribute("font-size", "10.5");
      txt.setAttribute("fill", "var(--text-primary)");
      txt.textContent = lblText;
      g.appendChild(txt);

      const tip = document.createElementNS(ns, "title");
      tip.textContent = `${n.qualified_name} (${n.file}:${n.start_line || 1})`;
      g.appendChild(tip);

      const activate = () => {
        if (typeof onSelectNode === "function") onSelectNode(n);
      };
      g.addEventListener("click", activate);
      g.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          activate();
        }
      });
      viewport.appendChild(g);
    }

    svg.appendChild(viewport);
    container.appendChild(svg);

    // Group identical (src, dst, kind, status) edges cleanly so the table never floods
    const grouped = new Map();
    for (const e of edges) {
      const k = `${e.src}|${e.dst}|${e.kind}|${e.status}`;
      if (!grouped.has(k)) {
        grouped.set(k, { ...e, count: 1 });
      } else {
        grouped.get(k).count += 1;
      }
    }

    const wrap = document.createElement("div");
    wrap.className = "table-scroll learn-card";
    const tbl = document.createElement("table");
    tbl.className = "data-table";
    const thead = document.createElement("thead");
    const hr = document.createElement("tr");
    for (const h of ["Source", "Target", "Kind", "Count", "Status", "Method", "Confidence"]) {
      const th = document.createElement("th");
      th.textContent = h;
      hr.appendChild(th);
    }
    thead.appendChild(hr);
    tbl.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const e of Array.from(grouped.values()).slice(0, 60)) {
      const tr = document.createElement("tr");
      const srcN = nodesById.get(e.src);
      const dstN = nodesById.get(e.dst);
      for (const val of [
        srcN ? `${srcN.label}${srcN.file ? ` (${srcN.file.split("/").pop()})` : ""}` : e.src,
        dstN ? `${dstN.label}${dstN.file ? ` (${dstN.file.split("/").pop()})` : ""}` : e.dst,
        e.kind,
        `×${e.count}`,
        e.status,
        e.method || "n/a",
        e.confidence,
      ]) {
        const td = document.createElement("td");
        td.textContent = String(val);
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    wrap.appendChild(tbl);
    tableContainer.appendChild(wrap);
  }

  window.RepoLensGraph = { renderNeighbourhoodGraph, openSvgLightbox };
})();
