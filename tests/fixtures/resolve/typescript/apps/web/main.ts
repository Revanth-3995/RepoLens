import { MemoryStore, Store, makeStore } from "@mono/core";
import * as coreNs from "@core/index";

export interface Runner {
  exec(s: Store): void;
}

export class AppRunner implements Runner {
  private store: MemoryStore;
  constructor() {
    this.store = new MemoryStore();
  }
  public exec(paramStore: Store): void {
    this.store.put("a");
    this.store.put("a2");
    paramStore.put("b");
    const s2 = makeStore();
    s2.put("c");
    coreNs.makeStore();
    this.audit("exec");
  }
  private audit(msg: string): void {
    console.log(msg);
  }
}

export class ExtendedRunner extends AppRunner {
  public exec(paramStore: Store): void {
    super.exec(paramStore);
  }
}

export const start = (): void => {
  const runner = new AppRunner();
  const ext = new ExtendedRunner();
  const s = makeStore();
  runner.exec(s);
  ext.exec(s);
  s.put("d");
  makeStore();
  coreNs.makeStore();
  console.log("started");
};
