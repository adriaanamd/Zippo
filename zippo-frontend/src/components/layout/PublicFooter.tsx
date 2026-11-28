"use client";

import { useRouter } from "next/navigation";
import { Brand } from "@/components/ui/Brand";

const FOOTER_LINK_CLASS = "border-0 bg-transparent p-0 text-[11px] text-white no-underline";

export function PublicFooter() {
  const router = useRouter();

  return (
    <footer className="grid grid-cols-[auto_1fr_auto] items-center gap-[70px] bg-[#520c13] px-[max(32px,calc((100vw-1176px)/2))] py-[50px] text-white max-mobile:grid-cols-1 max-mobile:gap-[25px] max-mobile:px-[22px] max-mobile:py-10">
      <Brand light />
      <p className="m-0 max-w-[500px] text-[11px] text-[#dfb8bd]">
        Frontend demonstration for Olongapo City. Catalogs, delivery estimates, shops, riders, and
        tracking are simulated.
      </p>
      <div className="flex gap-5">
        <a className={FOOTER_LINK_CLASS} href="#gifts">
          Gifts
        </a>
        <button className={FOOTER_LINK_CLASS} onClick={() => router.push("/vendor/dashboard")}>
          Vendor Centre
        </button>
        <button className={FOOTER_LINK_CLASS} onClick={() => router.push("/rider/dashboard")}>
          Rider Portal
        </button>
        <button className={FOOTER_LINK_CLASS} onClick={() => router.push("/admin/dashboard")}>
          Operations
        </button>
      </div>
    </footer>
  );
}
