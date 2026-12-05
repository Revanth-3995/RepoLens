import { BaseService, helper } from "./service";
const path = require("path");
const dyn = require(modName);

export class AppService extends BaseService {
  run() {
    helper("go");
    return this.ping();
  }
}
