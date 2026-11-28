"use client";

import { useRouter } from "next/navigation";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function HeroSection() {
  const router = useRouter();

  return (
    <section className="grid min-h-[660px] grid-cols-[0.92fr_1.08fr] items-center overflow-hidden bg-rose max-tablet:grid-cols-1 max-mobile:min-h-0">
      <div className="relative z-[1] py-[78px] pl-[max(40px,calc((100vw-1240px)/2))] pr-10 max-tablet:px-[35px] max-tablet:py-[70px] max-mobile:px-[22px] max-mobile:pb-[45px] max-mobile:pt-[55px]">
        <div className={eyebrowClass()}>Local gifting, made thoughtful</div>
        <h1 className="mb-[27px] max-w-[680px] font-serif text-[clamp(45px,5.2vw,77px)] font-normal leading-[0.98] tracking-[-0.035em] max-mobile:text-[43px]">
          Find the perfect gift.
          <br />
          <em className="font-normal text-burgundy">We’ll handle the rest.</em>
        </h1>
        <p className="max-w-[580px] text-[17px] leading-[1.75] text-[#51545a]">
          Thoughtful gifts from local shops, matched to your budget and delivered right on time in
          Olongapo City.
        </p>
        <div className="my-[29px] flex gap-3 max-mobile:flex-col max-mobile:items-stretch">
          <button
            className={buttonClass({ size: "large" })}
            onClick={() => router.push("/app/gift")}
          >
            Find my gift <ArrowIcon />
          </button>
          <button
            className={buttonClass({ variant: "secondary", size: "large" })}
            onClick={() => router.push("/app/recommendations")}
          >
            Browse gifts
          </button>
        </div>
        <div className="flex gap-[22px] text-[12px] font-semibold text-[#585858] max-mobile:flex-wrap max-mobile:gap-x-[15px] max-mobile:gap-y-2.5 [&_span]:flex [&_span]:items-center [&_span]:gap-1.5 [&_svg]:w-3.5 [&_svg]:text-burgundy">
          <span>
            <CheckIcon /> Budget-safe picks
          </span>
          <span>
            <CheckIcon /> Local shops
          </span>
          <span>
            <CheckIcon /> Cash on delivery
          </span>
        </div>
      </div>
      <div className="relative min-h-[660px] self-stretch after:pointer-events-none after:absolute after:inset-0 after:bg-[linear-gradient(90deg,var(--color-rose)_0,transparent_26%)] after:content-[''] max-tablet:min-h-[430px] max-mobile:min-h-[360px]">
        <img
          className="block h-full w-full object-cover"
          src="/gift-editorial.png"
          alt="A curated gift box, flowers, chocolates and celebration cake"
        />
        <div className="absolute bottom-[42px] left-[9%] z-[2] flex flex-col rounded-[13px] bg-white/94 px-[22px] py-[18px] shadow-[0_16px_40px_rgba(57,28,27,0.18)] backdrop-blur-[10px] max-mobile:bottom-[18px] max-mobile:left-[18px]">
          <span className="text-[10px] text-muted">Delivering in</span>
          <strong className="my-[3px] text-burgundy">Olongapo City</strong>
          <small className="text-[10px] text-muted">Scheduled delivery slots</small>
        </div>
      </div>
    </section>
  );
}
