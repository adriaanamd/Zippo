import { RoleWorkspaceLayout } from "@/components/layout/RoleWorkspaceLayout";

export default function RiderLayout({ children }: { children: React.ReactNode }) {
  return <RoleWorkspaceLayout role="rider">{children}</RoleWorkspaceLayout>;
}
