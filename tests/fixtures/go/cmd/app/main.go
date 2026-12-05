package main

import (
	"fmt"

	"example.com/demo/pkg/store"
)

func run() {
	r := &store.MemoryRepo{}
	_ = r.Save("1")
	fmt.Println("done")
}

func main() {
	run()
}
