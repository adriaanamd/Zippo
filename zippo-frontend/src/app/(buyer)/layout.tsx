import { RoleWorkspaceLayout } from "@/components/layout/RoleWorkspaceLayout";

export default function BuyerLayout({ children }: { children: React.ReactNode }) {
  return <RoleWorkspaceLayout role="buyer">{children}</RoleWorkspaceLayout>;
}
