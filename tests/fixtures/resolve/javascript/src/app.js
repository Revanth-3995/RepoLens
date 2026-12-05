import * as fs from "fs";
import * as path from "path";
import { BaseHandler, sameName, utilA as aliasedUtil } from "./base";
const idx = require("./index");

export class ChildHandler extends BaseHandler {
  handle(x) {
    return super.handle(x);
  }
  extra(y) {
    return this.clean(y);
  }
}

export function batchRun() {
  const c1 = new ChildHandler();
  const c2 = new BaseHandler();
  c1.handle("a");
  c1.extra("b");
  c2.handle("c");
  c2.clean("d");
  sameName();
  aliasedUtil();
  idx.sameName();
  path.join("a", "b");
  return c1;
}

export const runArrow = (dynName) => {
  const h = new ChildHandler();
  h.handle("hi");
  aliasedUtil();
  idx.sameName();
  const fnRef = aliasedUtil;
  fnRef();
  batchRun();
  fs.existsSync("a");
  console.log("ok");
  const dynMod = require(dynName);
  eval("1+1");
  h.handle.bind(h);
  return dynMod;
};

test("runArrow works", () => {
  runArrow("path");
  batchRun();
});
