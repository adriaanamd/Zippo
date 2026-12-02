import type { Role } from "@/types/role";

export type WorkspaceLink = {
  role: Role;
  label: string;
  href: string;
  roles: readonly string[];
};

export const WORKSPACES: readonly WorkspaceLink[] = [
  { role: "buyer", label: "Buyer", href: "/app/recommendations", roles: ["buyer"] },
  {
    role: "vendor",
    label: "Vendor",
    href: "/vendor/dashboard",
    roles: ["vendor", "vendor_owner", "vendor_staff"],
  },
  { role: "rider", label: "Driver / rider", href: "/rider/dashboard", roles: ["rider", "driver"] },
  {
    role: "admin",
    label: "Operations",
    href: "/admin/dashboard",
    roles: ["admin", "ops_admin", "super_admin"],
  },
];

export function hasWorkspaceRole(userRoles: readonly string[], role: Role): boolean {
  const workspace = WORKSPACES.find((item) => item.role === role);
  return Boolean(workspace && workspace.roles.some((candidate) => userRoles.includes(candidate)));
}

export function getAvailableWorkspaces(userRoles: readonly string[]): WorkspaceLink[] {
  return WORKSPACES.filter((workspace) => hasWorkspaceRole(userRoles, workspace.role));
}

export function getDefaultWorkspacePath(userRoles: readonly string[]): string {
  const priority: Role[] = ["admin", "vendor", "rider", "buyer"];
  const workspace = priority
    .map((role) => WORKSPACES.find((item) => item.role === role))
    .find((item) => item && hasWorkspaceRole(userRoles, item.role));
  return workspace?.href ?? "/app/recommendations";
}

function workspaceRoleForPath(path: string): Role | null {
  if (path === "/admin" || path.startsWith("/admin/")) return "admin";
  if (path === "/vendor" || path.startsWith("/vendor/")) return "vendor";
  if (
    path === "/rider" ||
    path.startsWith("/rider/") ||
    path === "/driver" ||
    path.startsWith("/driver/")
  ) {
    return "rider";
  }
  if (
    path === "/buyer" ||
    path.startsWith("/buyer/") ||
    path === "/app" ||
    path.startsWith("/app/") ||
    path === "/cart" ||
    path === "/checkout"
  ) {
    return "buyer";
  }
  return null;
}

export function getAuthenticatedDestination(
  userRoles: readonly string[],
  requestedPath: string | null,
): string {
  if (
    requestedPath &&
    requestedPath.startsWith("/") &&
    !requestedPath.startsWith("//") &&
    !requestedPath.includes("\\")
  ) {
    const requestedRole = workspaceRoleForPath(requestedPath);
    if (requestedRole && hasWorkspaceRole(userRoles, requestedRole)) return requestedPath;
  }
  return getDefaultWorkspacePath(userRoles);
}
