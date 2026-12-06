// SPDX-License-Identifier: OWNERS-TO-DECIDE
// Original tiny JavaScript client module bundled solely for `repolens demo`.

export function buildEndpoint(base, route) {
  if (!base || !route) {
    return "";
  }
  return base.replace(/\/+$/, "") + "/" + route.replace(/^\/+/, "");
}

export function formatRequest(route) {
  const url = buildEndpoint("http://localhost:8765", route);
  return { url: url, method: "GET" };
}
