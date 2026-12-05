package main

import (
	"fmt"
	"os"
	"reflect"
	"strings"

	st "acme.dev/demo/pkg/store"
)

func runReader(r st.Reader) string {
	return r.Read("k")
}

func formatKey(k string) string {
	return strings.TrimSpace(k)
}

func audit(msg string) {
	fmt.Println(msg)
}

func main() {
	fs := st.NewFileStore()
	bs := &st.BaseStore{}
	bs.Read("x")
	fs.Read("y")
	k := formatKey(" abc ")
	res := runReader(fs)
	st.PackageHelper(k)
	audit(res)
	os.Getenv("HOME")
	fmt.Println(res)
	_ = reflect.TypeOf(fs)
}
