"use client";

import { useRouter } from "next/navigation";
import { Brand } from "@/components/ui/Brand";

export function PublicFooter() {
  const router = useRouter();

  return (
    <footer>
      <Brand light />
      <p>
        Frontend demonstration for Olongapo City. Catalogs, delivery estimates, shops, riders, and
        tracking are simulated.
      </p>
      <div>
        <a href="#gifts">Gifts</a>
        <button onClick={() => router.push("/vendor/dashboard")}>Vendor Centre</button>
        <button onClick={() => router.push("/rider/dashboard")}>Rider Portal</button>
        <button onClick={() => router.push("/admin/dashboard")}>Operations</button>
      </div>
    </footer>
  );
}
