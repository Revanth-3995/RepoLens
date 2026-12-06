/* Offline zero-CDN SVG Neighbourhood Graph Renderer (Task D). */
(function () {
  const KIND_COLORS = {
    calls: "#2563eb",
    imports: "#0d9488",
    inherits: "#7c3aed",
    implements: "#9333ea",
    tests: "#16a34a",
    references: "#64748b",
  };

  function statusDash(status) {
    if (status === "resolved") return "";
    if (status === "ambiguous") return "6,4";
    return "2,4";
  }

  function renderNeighbourhoodGraph(container, tableContainer, data, onSelectNode) {
    container.textContent = "";
    tableContainer.textContent = "";
    const nodes = data.nodes || [];
    const edges = data.edges || [];
    if (!nodes.length) {
      const p = document.createElement("p");
      p.textContent = "No nodes in neighbourhood.";
      p.style.padding = "1rem";
      container.appendChild(p);
      return;
    }

    const W = Math.max(container.clientWidth || 640, 520);
    const H = Math.max(container.clientHeight || 380, 340);
    const cx = W / 2;
    const cy = H / 2;

    const pos = {};
    const center = nodes.find((n) => n.is_center) || nodes[0];
    pos[center.id] = { x: cx, y: cy };
    const others = nodes.filter((n) => n.id !== center.id);
    const ringRadius = Math.min(cx, cy) * 0.74;
    others.forEach((n, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(1, others.length);
      pos[n.id] = {
        x: cx + ringRadius * Math.cos(angle),
        y: cy + ringRadius * Math.sin(angle),
      };
    });

    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", "100%");

    const defs = document.createElementNS(ns, "defs");
    const marker = document.createElementNS(ns, "marker");
    marker.setAttribute("id", "arrow");
    marker.setAttribute("viewBox", "0 0 10 10");
    marker.setAttribute("refX", "18");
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

    for (const e of edges) {
      const a = pos[e.src];
      const b = pos[e.dst];
      if (!a || !b) continue;
      const line = document.createElementNS(ns, "line");
      line.setAttribute("x1", a.x.toFixed(1));
      line.setAttribute("y1", a.y.toFixed(1));
      line.setAttribute("x2", b.x.toFixed(1));
      line.setAttribute("y2", b.y.toFixed(1));
      line.setAttribute("stroke", KIND_COLORS[e.kind] || "#475569");
      line.setAttribute("stroke-width", e.status === "resolved" ? "2" : "1.5");
      const dash = statusDash(e.status);
      if (dash) line.setAttribute("stroke-dasharray", dash);
      line.setAttribute("marker-end", "url(#arrow)");
      const title = document.createElementNS(ns, "title");
      title.textContent = `${e.kind} (${e.status}, ${e.method || "n/a"}, conf=${e.confidence})`;
      line.appendChild(title);
      svg.appendChild(line);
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
      circ.setAttribute("r", n.is_center ? "15" : "10");
      circ.setAttribute("fill", n.is_center ? "#1d4ed8" : "#ffffff");
      circ.setAttribute("stroke", n.is_center ? "#1e3a8a" : "#334155");
      circ.setAttribute("stroke-width", "2");
      g.appendChild(circ);

      const lbl = document.createElementNS(ns, "text");
      lbl.setAttribute("x", (p.x + 14).toFixed(1));
      lbl.setAttribute("y", (p.y + 4).toFixed(1));
      lbl.setAttribute("font-size", "11");
      lbl.setAttribute("fill", "#0f172a");
      lbl.textContent = n.label;
      g.appendChild(lbl);

      g.addEventListener("click", () => onSelectNode(n));
      g.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          onSelectNode(n);
        }
      });
      svg.appendChild(g);
    }
    container.appendChild(svg);

    // Accessible text list fallback
    const ul = document.createElement("ul");
    ul.style.fontSize = "0.8rem";
    for (const e of edges) {
      const li = document.createElement("li");
      li.textContent = `[${e.kind} / ${e.status} / ${e.method}] ${e.src} -> ${e.dst}`;
      ul.appendChild(li);
    }
    tableContainer.appendChild(ul);
  }

  window.RepoLensGraph = { renderNeighbourhoodGraph };
})();
