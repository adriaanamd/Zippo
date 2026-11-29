"use client";

import { useRouter } from "next/navigation";
import { LANDING_OCCASIONS } from "@/lib/constants/zippo";
import { eyebrowClass, sectionHeadingClass, textButtonClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

const OCCASION_ART_BACKGROUNDS = [
  "bg-warm",
  "bg-[#f3e7e3]",
  "bg-[#f0ece7]",
  "bg-[#f7e3e5]",
  "bg-[#eee8e5]",
  "bg-[#f5eded]",
] as const;

export function OccasionsSection() {
  const router = useRouter();

  return (
    <section
      className="mx-auto max-w-[1240px] px-8 py-[90px] max-mobile:px-5 max-mobile:py-[60px]"
      id="gifts"
    >
      <div className={sectionHeadingClass}>
        <div>
          <span className={eyebrowClass()}>Start with the moment</span>
          <h2 className="m-0 font-serif text-[38px] font-normal">What are we celebrating?</h2>
        </div>
        <button className={textButtonClass} onClick={() => router.push("/app/gift")}>
          See all occasions <ArrowIcon />
        </button>
      </div>
      <div className="grid grid-cols-6 gap-3.5 max-tablet:grid-cols-3 max-mobile:grid-cols-2">
        {LANDING_OCCASIONS.map((item, index) => (
          <button
            onClick={() => router.push("/app/gift")}
            className="overflow-hidden rounded-[14px] border border-line bg-white pb-[18px] text-left transition duration-200 hover:-translate-y-1 hover:border-[#d5b3b6] hover:shadow-[0_15px_34px_rgba(63,29,28,0.09)]"
            key={item}
          >
            <span
              className={`flex h-[104px] items-center justify-center ${
                OCCASION_ART_BACKGROUNDS[index % OCCASION_ART_BACKGROUNDS.length]
              }`}
            >
              <i className="relative h-[43px] w-[43px] rounded-full border-8 border-burgundy before:absolute before:-top-5 before:left-[9px] before:h-[38px] before:w-2 before:-rotate-[35deg] before:bg-burgundy before:content-[''] after:absolute after:-top-5 after:right-[9px] after:h-[38px] after:w-2 after:rotate-[35deg] after:bg-burgundy after:content-['']" />
            </span>
            <strong className="mt-[15px] block px-3.5 text-[14px]">{item}</strong>
            <small className="mt-1 block px-3.5 text-[10px] text-muted">
              Find a thoughtful match
            </small>
          </button>
        ))}
      </div>
    </section>
  );
}
