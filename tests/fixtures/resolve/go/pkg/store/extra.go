package store

func PackageHelper(s string) string {
	return s
}

func UseSamePkg() string {
	fs := NewFileStore()
	return PackageHelper(fs.Read("1"))
}
