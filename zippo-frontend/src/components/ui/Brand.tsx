type BrandProps = {
  light?: boolean;
  compact?: boolean;
  hideTypeOnMobile?: boolean;
  hideTaglineOnMobile?: boolean;
  className?: string;
};

export function Brand({
  light = false,
  compact = false,
  hideTypeOnMobile = false,
  hideTaglineOnMobile = false,
  className = "",
}: BrandProps) {
  return (
    <div
      className={`flex items-center gap-2.5 ${light ? "text-white" : "text-burgundy"} ${className}`.trim()}
    >
      <div className="relative flex h-9 w-12 items-center justify-center" aria-hidden="true">
        <span className="absolute left-0 top-[13px] h-1 w-4 -skew-x-[24deg] rounded-[1px] bg-current" />
        <span className="absolute left-[3px] top-[21px] h-1 w-3 -skew-x-[24deg] rounded-[1px] bg-current" />
        <b className="text-[36px] font-black italic leading-none tracking-[-0.15em]">Z</b>
        <span className="absolute bottom-[3px] right-0 h-3 w-[13px] -skew-y-[8deg] border-2 border-current" />
      </div>
      {!compact && (
        <div
          className={`flex flex-col text-left ${hideTypeOnMobile ? "max-mobile:hidden" : ""}`.trim()}
        >
          <strong className="text-[19px] leading-none tracking-[0.18em]">ZIPPO</strong>
          <small
            className={`mt-1 text-[8px] tracking-[0.02em] ${
              hideTaglineOnMobile ? "max-mobile:hidden" : ""
            }`.trim()}
          >
            Zip your pick. We make it quick.
          </small>
        </div>
      )}
    </div>
  );
}
