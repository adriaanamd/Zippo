"use client";

import { useRouter } from "next/navigation";
import { buttonClass } from "@/lib/styles/primitives";
import { Brand } from "@/components/ui/Brand";

const NAV_LINK_CLASS =
  "border-0 bg-transparent p-0 text-[13px] font-semibold text-[#404040] no-underline";

export function PublicHeader() {
  const router = useRouter();

  return (
    <header className="mx-auto flex h-[78px] max-w-[1320px] items-center justify-between bg-white px-9 max-mobile:h-[68px] max-mobile:px-[17px]">
      <button className="border-0 bg-transparent p-0 text-inherit" onClick={() => router.push("/")}>
        <Brand hideTaglineOnMobile />
      </button>
      <nav className="flex gap-8 max-tablet:hidden" aria-label="Main navigation">
        <a className={NAV_LINK_CLASS} href="#gifts">
          Browse gifts
        </a>
        <a className={NAV_LINK_CLASS} href="#how">
          How it works
        </a>
        <button className={NAV_LINK_CLASS} onClick={() => router.push("/vendor/dashboard")}>
          Vendor Centre
        </button>
        <button className={NAV_LINK_CLASS} onClick={() => router.push("/rider/dashboard")}>
          Become a rider
        </button>
        <button className={NAV_LINK_CLASS} onClick={() => router.push("/admin/dashboard")}>
          Operations
        </button>
      </nav>
      <div className="flex items-center gap-3">
        <button
          className="border-0 bg-transparent p-2.5 text-[13px] font-bold text-inherit max-mobile:hidden"
          onClick={() => router.push("/login")}
        >
          Sign in
        </button>
        <button className={buttonClass({ size: "small" })} onClick={() => router.push("/app/gift")}>
          Find my gift
        </button>
      </div>
    </header>
  );
}
