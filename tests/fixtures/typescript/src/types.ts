export interface Greeter {
  greet(name: string): string;
}

export enum Role {
  Admin = "ADMIN",
  User = "USER",
}

export class BaseGreeter {
  protected format(s: string): string {
    return s.trim();
  }
}
