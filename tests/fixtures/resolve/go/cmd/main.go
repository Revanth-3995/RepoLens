package main

import (
	"fmt"
	"os"
	"reflect"
	"strings"

	c "acme.dev/demo/pkg/cache"
	st "acme.dev/demo/pkg/store"
)

func runReader(r st.Reader) string {
	return r.Read("k")
}

func runRecorder(rec c.Recorder) int {
	return rec.Record("hit")
}

func Save(localKey string) string {
	return localKey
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
	c.PackageHelper(k)
	mc := c.NewMemoryCache()
	_ = runRecorder(mc)
	_ = mc.Record("main")
	_ = c.Lookup(k)
	_ = c.Save(k, res)
	_ = st.Save(k)
	_ = Save(k)
	fn := formatKey
	_ = fn(res)
	audit(res)
	os.Getenv("HOME")
	fmt.Println(res)
	_ = reflect.TypeOf(fs)
}
