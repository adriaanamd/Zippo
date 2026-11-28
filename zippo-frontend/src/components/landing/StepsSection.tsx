"use client";

import { useRouter } from "next/navigation";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";

const STEPS = [
  ["01", "Tell us the occasion", "Share who it’s for, your budget, and the delivery window."],
  ["02", "Choose from three picks", "See a few available gifts with a clear reason for each."],
  ["03", "Schedule with confidence", "Review fees, choose who pays cash, and follow the delivery."],
] as const;

export function StepsSection() {
  const router = useRouter();

  return (
    <section
      className="grid grid-cols-[0.9fr_1.1fr] gap-[110px] bg-burgundy px-[max(32px,calc((100vw-1176px)/2))] py-[90px] text-white max-tablet:grid-cols-1 max-tablet:gap-[50px] max-mobile:px-[22px] max-mobile:py-[65px]"
      id="how"
    >
      <div>
        <span className={eyebrowClass(true)}>Simple by design</span>
        <h2 className="font-serif text-[47px] font-normal leading-[1.04] tracking-[-0.035em] max-mobile:text-[39px]">
          From “I need a gift”
          <br />
          to ready in minutes.
        </h2>
        <p className="max-w-[450px] text-[14px] leading-[1.7] text-[#edcdd0]">
          Tell us about the moment. We’ll narrow a local catalog to a few clear, budget-safe
          choices.
        </p>
        <button
          className={buttonClass({ variant: "white", className: "mt-[15px]" })}
          onClick={() => router.push("/app/gift")}
        >
          Start a gift request
        </button>
      </div>
      <div className="border-t border-white/20">
        {STEPS.map(([n, title, copy]) => (
          <div
            className="grid grid-cols-[55px_1fr] gap-6 border-b border-white/20 py-[27px]"
            key={n}
          >
            <b className="font-serif text-[24px] font-normal text-[#efb9bf]">{n}</b>
            <div>
              <h3 className="mb-2 mt-0 text-[18px]">{title}</h3>
              <p className="m-0 text-[12px] leading-[1.6] text-[#e8c6ca]">{copy}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
