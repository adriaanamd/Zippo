"use client";

import { useRouter } from "next/navigation";
import type { Role } from "@/types/role";
import { useCart } from "@/providers/CartProvider";
import { Brand } from "@/components/ui/Brand";

const PORTAL_TITLE: Record<Exclude<Role, "buyer">, string> = {
  vendor: "Vendor workspace",
  rider: "Rider shift",
  admin: "Operations control",
};

export function AppHeader({ role }: { role: Role }) {
  const router = useRouter();
  const { cart } = useCart();

  return (
    <header className="app-header">
      <button className="logo-button" onClick={() => router.push("/")}>
        <Brand light />
      </button>
      <nav>
        {role === "buyer" ? (
          <>
            <button onClick={() => router.push("/app/recommendations")}>Gifts</button>
            <button onClick={() => router.push("/app/gift")}>Gift finder</button>
            <button onClick={() => router.push("/app/orders")}>My orders</button>
            <button onClick={() => router.push("/app/profile")}>Profile</button>
          </>
        ) : (
          <span className="portal-title">{PORTAL_TITLE[role]}</span>
        )}
      </nav>
      <div className="app-header-actions">
        {role === "buyer" && (
          <button className="cart-button" onClick={() => router.push("/cart")}>
            Cart <b>{cart ? 1 : 0}</b>
          </button>
        )}
        <button
          className="avatar"
          aria-label="Sign out of demo"
          title="Sign out of demo"
          onClick={() => router.push("/login")}
        >
          {role === "buyer" ? "MS" : role.charAt(0).toUpperCase()}
        </button>
      </div>
    </header>
  );
}
