import { RoleWorkspaceLayout } from "@/components/layout/RoleWorkspaceLayout";

export default function VendorLayout({ children }: { children: React.ReactNode }) {
  return <RoleWorkspaceLayout role="vendor">{children}</RoleWorkspaceLayout>;
}
