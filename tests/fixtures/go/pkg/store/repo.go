package store

// Repo stores entities.
type Repo interface {
	Save(id string) error
}

type MemoryRepo struct {
	Count int
}

func (m *MemoryRepo) Save(id string) error {
	m.Count++
	return nil
}
