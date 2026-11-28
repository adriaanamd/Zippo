import type { Role } from "@/types/role";
import { AppHeader } from "@/components/layout/AppHeader";

type RoleWorkspaceLayoutProps = {
  role: Role;
  children: React.ReactNode;
};

export function RoleWorkspaceLayout({ role, children }: RoleWorkspaceLayoutProps) {
  return (
    <>
      <AppHeader role={role} />
      <main>{children}</main>
    </>
  );
}
