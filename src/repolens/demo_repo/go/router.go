// SPDX-License-Identifier: OWNERS-TO-DECIDE
// Original tiny Go router module bundled solely for `repolens demo`.
package demo

func validateRoute(path string) bool {
	if path == "" || path[0] != '/' {
		return false
	}
	return true
}

func DispatchRoute(path string) string {
	if !validateRoute(path) {
		return "invalid"
	}
	return "ok:" + path
}
