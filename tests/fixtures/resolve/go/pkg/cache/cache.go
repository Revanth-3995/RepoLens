package cache

type Recorder interface {
	Record(event string) int
}

type MemoryCache struct {
	hits int
}

func (m *MemoryCache) Record(event string) int {
	m.hits++
	return m.hits
}

func NewMemoryCache() *MemoryCache {
	return &MemoryCache{hits: 0}
}

func Save(k string, v string) string {
	return k + "=" + v
}

func Lookup(k string) string {
	return Save(k, "default")
}

func PackageHelper(tag string) string {
	return "cache:" + tag
}
