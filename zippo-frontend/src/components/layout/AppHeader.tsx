"use client";

import { useRouter } from "next/navigation";
import type { Role } from "@/types/role";
import { getAvailableWorkspaces } from "@/lib/auth/workspaces";
import { useAuth } from "@/providers/AuthProvider";
import { useCart } from "@/providers/CartProvider";
import { Brand } from "@/components/ui/Brand";

const PORTAL_TITLE: Record<Exclude<Role, "buyer">, string> = {
  vendor: "Vendor workspace",
  rider: "Rider shift",
  admin: "Operations control",
};

const BUYER_NAV_CLASS = "border-0 bg-transparent text-[12px] font-semibold text-[#f4dce0]";

export function AppHeader({ role }: { role: Role }) {
  const router = useRouter();
  const { user } = useAuth();
  const { quantity } = useCart();
  const workspaces = user ? getAvailableWorkspaces(user.roles) : [];
  const canSwitchFromCurrent = workspaces.some((workspace) => workspace.role === role);
  const initials = user?.full_name
    ? user.full_name
        .split(/\s+/)
        .slice(0, 2)
        .map((p) => p.charAt(0).toUpperCase())
        .join("")
    : role.charAt(0).toUpperCase();

  return (
    <header className="flex h-[74px] items-center gap-[70px] bg-burgundy px-[max(24px,calc((100vw-1240px)/2))] text-white max-mobile:h-[66px] max-mobile:gap-[15px] max-mobile:px-4">
      <button className="border-0 bg-transparent p-0 text-inherit" onClick={() => router.push("/")}>
        <Brand light hideTypeOnMobile />
      </button>
      <nav className="flex flex-1 gap-[30px] max-mobile:hidden">
        {role === "buyer" ? (
          <>
            <button className={BUYER_NAV_CLASS} onClick={() => router.push("/app/recommendations")}>
              Gifts
            </button>
            <button className={BUYER_NAV_CLASS} onClick={() => router.push("/app/gift")}>
              Gift finder
            </button>
            <button className={BUYER_NAV_CLASS} onClick={() => router.push("/app/orders")}>
              My orders
            </button>
            <button className={BUYER_NAV_CLASS} onClick={() => router.push("/app/profile")}>
              Profile
            </button>
          </>
        ) : (
          <span className="text-[12px] text-[#efcbd0]">{PORTAL_TITLE[role]}</span>
        )}
      </nav>
      <div className="flex items-center gap-[13px] max-mobile:ml-auto">
        {canSwitchFromCurrent && workspaces.length > 1 && (
          <label>
            <span className="sr-only">Switch workspace</span>
            <select
              aria-label="Switch workspace"
              className="max-w-[150px] rounded-[8px] border border-white/30 bg-transparent px-2 py-2 text-[10px] text-white outline-none max-mobile:max-w-[112px] [&_option]:text-ink"
              value={role}
              onChange={(event) => {
                const workspace = workspaces.find((item) => item.role === event.target.value);
                if (workspace) router.push(workspace.href);
              }}
            >
              {workspaces.map((workspace) => (
                <option key={workspace.role} value={workspace.role}>
                  {workspace.label}
                </option>
              ))}
            </select>
          </label>
        )}
        {role === "buyer" && (
          <button
            className="rounded-[8px] border border-white/30 bg-transparent px-[11px] py-2 text-[11px] text-white"
            onClick={() => router.push("/cart")}
          >
            Cart{" "}
            <b className="ml-[5px] rounded-full bg-white px-1.5 py-[2px] text-burgundy">
              {quantity}
            </b>
          </button>
        )}
        <button
          className="h-[34px] w-[34px] rounded-full border-0 bg-[#f5d8dc] text-[10px] font-extrabold text-burgundy"
          aria-label="Account & sign in"
          title="Account & sign in"
          onClick={() => router.push("/login")}
        >
          {initials}
        </button>
      </div>
    </header>
  );
}
