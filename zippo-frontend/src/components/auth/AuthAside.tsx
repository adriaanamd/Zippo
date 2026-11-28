import { eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { Brand } from "@/components/ui/Brand";

export function AuthAside() {
  return (
    <aside className="relative flex min-h-screen flex-col justify-between overflow-hidden bg-burgundy bg-[url('/gift-editorial.png')] bg-cover bg-center px-[clamp(35px,5vw,80px)] py-[45px] text-white max-tablet:px-7 max-tablet:py-[35px] max-mobile:hidden">
      <div className="absolute inset-0 bg-[linear-gradient(150deg,rgba(91,8,17,0.97)_8%,rgba(139,21,32,0.87)_52%,rgba(75,7,14,0.94))]" />
      <div className="relative z-[1]">
        <Brand light />
      </div>
      <div className="relative z-[1] max-w-[530px]">
        <span className={eyebrowClass(true)}>Made for meaningful moments</span>
        <h2 className="mb-[22px] font-serif text-[clamp(43px,5vw,68px)] font-normal leading-[1.02] tracking-[-0.03em] max-tablet:text-[45px]">
          A thoughtful gift is closer than you think.
        </h2>
        <p className="max-w-[460px] text-[14px] leading-[1.75] text-[#f2d7da]">
          Discover local gifts, stay within budget, and schedule every surprise with clarity.
        </p>
        <div className="mt-7 flex flex-wrap gap-x-[18px] gap-y-[11px] max-tablet:flex-col [&_span]:flex [&_span]:items-center [&_span]:gap-1.5 [&_span]:text-[10px] [&_span]:font-semibold [&_svg]:w-[13px]">
          <span>
            <CheckIcon /> Cash on delivery
          </span>
          <span>
            <CheckIcon /> Budget-safe picks
          </span>
          <span>
            <CheckIcon /> Local-first catalog
          </span>
        </div>
      </div>
      <small className="relative z-[1] text-[9px] tracking-[0.08em] text-[#e6bdc1]">
        Olongapo City · Frontend demonstration
      </small>
    </aside>
  );
}
