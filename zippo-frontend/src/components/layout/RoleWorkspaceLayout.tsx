"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import type { Role } from "@/types/role";
import { getDefaultWorkspacePath, hasWorkspaceRole } from "@/lib/auth/workspaces";
import { useAuth } from "@/providers/AuthProvider";
import { AppHeader } from "@/components/layout/AppHeader";

type RoleWorkspaceLayoutProps = {
  role: Role;
  children: React.ReactNode;
};

export function RoleWorkspaceLayout({ role, children }: RoleWorkspaceLayoutProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, token, isHydrated } = useAuth();
  const isPublicBuyerWorkspace = role === "buyer";
  const hasAccess = Boolean(user && hasWorkspaceRole(user.roles, role));

  useEffect(() => {
    if (isPublicBuyerWorkspace || !isHydrated) return;
    if (!user || !token) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    if (!hasAccess) router.replace(getDefaultWorkspacePath(user.roles));
  }, [hasAccess, isHydrated, isPublicBuyerWorkspace, pathname, router, token, user]);

  if (!isPublicBuyerWorkspace && (!isHydrated || !user || !token || !hasAccess)) {
    return (
      <main className="grid min-h-screen place-items-center px-5 text-center text-sm text-muted">
        Checking workspace access...
      </main>
    );
  }

  return (
    <>
      <AppHeader role={role} />
      <main>{children}</main>
    </>
  );
}
