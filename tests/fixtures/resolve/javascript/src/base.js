export class BaseHandler {
  handle(x) {
    return this.clean(x);
  }
  clean(v) {
    return v;
  }
}

export function utilA() {
  return 1;
}

export function sameName() {
  return "base";
}
