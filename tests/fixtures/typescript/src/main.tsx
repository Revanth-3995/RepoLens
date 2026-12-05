import { BaseGreeter, Greeter, Role } from "./types";

export class UserGreeter extends BaseGreeter implements Greeter {
  public greet(name: string): string {
    return this.format(name);
  }
}

export const run = (): string => {
  const g = new UserGreeter();
  return g.greet(Role.User);
};
