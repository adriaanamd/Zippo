import { RoleWorkspaceLayout } from "@/components/layout/RoleWorkspaceLayout";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <RoleWorkspaceLayout role="admin">{children}</RoleWorkspaceLayout>;
}
