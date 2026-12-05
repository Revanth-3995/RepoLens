export interface Store {
  put(key: string): void;
}

export class MemoryStore implements Store {
  public put(key: string): void {
    this.notify(key);
  }
  private notify(k: string): void {
    console.log(k);
  }
}

export function makeStore(): MemoryStore {
  return new MemoryStore();
}
