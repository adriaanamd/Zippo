import type { Role } from "./role";

export type AuthMode = "signin" | "register" | "forgot" | "verify";

export type DemoAccount = {
  role: Role;
  title: string;
  copy: string;
  href: string;
  initials: string;
};
