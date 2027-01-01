/* Unified Early-Boot Theme Manager — Shared Across /, /app, /studio, /docs (Zero FOUC) */
(() => {
  "use strict";

  const STORAGE_KEY = "repolens-theme";
  const LEGACY_SITE_KEY = "repolens-site-theme";
  const VALID_MODES = ["system", "dark", "light"];
  const listeners = new Set();

  function readStoredMode() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved && VALID_MODES.includes(saved)) return saved;
      const legacy = localStorage.getItem(LEGACY_SITE_KEY);
      if (legacy && VALID_MODES.includes(legacy)) {
        localStorage.setItem(STORAGE_KEY, legacy);
        return legacy;
      }
    } catch (_err) {
      /* ignore storage access errors */
    }
    return "dark";
  }

  function resolveTheme(mode) {
    if (mode === "light" || mode === "dark") return mode;
    try {
      if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
        return "light";
      }
    } catch (_err) {
      /* default dark */
    }
    return "dark";
  }

  function applyThemeNow(mode) {
    const cleanMode = VALID_MODES.includes(mode) ? mode : "dark";
    const resolved = resolveTheme(cleanMode);
    const root = document.documentElement;
    root.setAttribute("data-theme", resolved);
    root.setAttribute("data-theme-mode", cleanMode);
    for (const fn of listeners) {
      try {
        fn(cleanMode, resolved);
      } catch (_err) {
        /* ignore subscriber error */
      }
    }
    return { mode: cleanMode, resolved };
  }

  function setMode(mode) {
    const cleanMode = VALID_MODES.includes(mode) ? mode : "dark";
    try {
      localStorage.setItem(STORAGE_KEY, cleanMode);
      localStorage.setItem(LEGACY_SITE_KEY, cleanMode);
    } catch (_err) {
      /* ignore */
    }
    return applyThemeNow(cleanMode);
  }

  function cycleMode() {
    const cur = document.documentElement.getAttribute("data-theme-mode") || readStoredMode();
    const order = ["dark", "light", "system"];
    const next = order[(order.indexOf(cur) + 1) % order.length];
    return setMode(next);
  }

  // Apply immediately in <head> before first paint to eliminate flash of wrong theme
  applyThemeNow(readStoredMode());

  try {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq && typeof mq.addEventListener === "function") {
      mq.addEventListener("change", () => {
        if ((document.documentElement.getAttribute("data-theme-mode") || "dark") === "system") {
          applyThemeNow("system");
        }
      });
    }
    window.addEventListener("storage", (ev) => {
      if (ev.key === STORAGE_KEY || ev.key === LEGACY_SITE_KEY) {
        applyThemeNow(readStoredMode());
      }
    });
  } catch (_err) {
    /* ignore */
  }

  window.RepoLensTheme = {
    getMode: () => document.documentElement.getAttribute("data-theme-mode") || readStoredMode(),
    getResolved: () => document.documentElement.getAttribute("data-theme") || resolveTheme(readStoredMode()),
    setMode,
    cycle: cycleMode,
    label: (m) => {
      const mode = m || (document.documentElement.getAttribute("data-theme-mode") || "dark");
      return mode === "light" ? "Light" : mode === "system" ? "System" : "Dark";
    },
    subscribe: (fn) => {
      if (typeof fn === "function") {
        listeners.add(fn);
        fn(
          document.documentElement.getAttribute("data-theme-mode") || readStoredMode(),
          document.documentElement.getAttribute("data-theme") || "dark"
        );
      }
    },
  };
})();
