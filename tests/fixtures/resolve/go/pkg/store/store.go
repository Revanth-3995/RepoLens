package store

type Reader interface {
	Read(id string) string
}

type BaseStore struct {
	Prefix string
}

func (b *BaseStore) Read(id string) string {
	return b.Prefix + id
}

type FileStore struct {
	BaseStore
}

func NewFileStore() *FileStore {
	return &FileStore{}
}

func Save(id string) string {
	return "store:" + id
}
