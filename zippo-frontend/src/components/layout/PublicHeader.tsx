"use client";

import { useRouter } from "next/navigation";
import { Brand } from "@/components/ui/Brand";

export function PublicHeader() {
  const router = useRouter();

  return (
    <header className="public-header">
      <button className="logo-button" onClick={() => router.push("/")}>
        <Brand />
      </button>
      <nav aria-label="Main navigation">
        <a href="#gifts">Browse gifts</a>
        <a href="#how">How it works</a>
        <button onClick={() => router.push("/vendor/dashboard")}>Vendor Centre</button>
        <button onClick={() => router.push("/rider/dashboard")}>Become a rider</button>
      </nav>
      <div className="header-actions">
        <button className="link-button" onClick={() => router.push("/login")}>
          Sign in
        </button>
        <button className="button small" onClick={() => router.push("/app/gift")}>
          Find my gift
        </button>
      </div>
    </header>
  );
}
