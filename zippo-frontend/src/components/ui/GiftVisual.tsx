import { resolveMediaUrl } from "@/lib/api/client";

type GiftVisualVariant = "card" | "mini" | "thumb";

type GiftVisualProps = {
  tone: string;
  imageUrl?: string;
  rank?: number;
  variant?: GiftVisualVariant;
};

const TONE_BG: Record<string, string> = {
  cream: "bg-[#f2ece4]",
  cocoa: "bg-[#e7d8d0]",
  sage: "bg-[#e1e8df]",
  red: "bg-[#ecd7d9]",
  gold: "bg-[#efe4ca]",
};

const VARIANT_CONTAINER: Record<GiftVisualVariant, string> = {
  card: "relative grid h-[226px] place-items-center",
  mini: "relative grid h-[110px] place-items-center rounded-[10px]",
  thumb: "relative grid h-[130px] place-items-center",
};

const VARIANT_SHAPE_SCALE: Record<GiftVisualVariant, string> = {
  card: "",
  mini: "scale-[0.48]",
  thumb: "scale-[0.55]",
};

/** Renders the stylized gift box illustration with tone and optional rank badge. */
export function GiftVisual({ tone, imageUrl, rank, variant = "card" }: GiftVisualProps) {
  const defaultBg = variant === "card" ? "bg-[#f8e6e8]" : "bg-rose";
  const toneClass = TONE_BG[tone] ?? defaultBg;
  const resolvedSrc = resolveMediaUrl(imageUrl);

  return (
    <div className={`${VARIANT_CONTAINER[variant]} ${toneClass} overflow-hidden`}>
      {resolvedSrc ? (
        <img className="absolute inset-0 h-full w-full object-cover" src={resolvedSrc} alt="" />
      ) : null}
      {resolvedSrc ? (
        <div className="absolute inset-0 bg-gradient-to-t from-black/15 to-transparent" />
      ) : null}
      {rank && (
        <span className="absolute left-3.5 top-3.5 rounded-full bg-white px-2.5 py-[7px] text-[10px] font-extrabold text-burgundy">
          Pick {rank}
        </span>
      )}
      {!resolvedSrc && (
        <div
          className={`relative h-[85px] w-[118px] rounded-[6px_6px_12px_12px] bg-burgundy shadow-[0_18px_28px_rgba(80,20,25,0.18)] before:absolute before:left-[53px] before:h-full before:w-3 before:bg-[#f6dfc8] before:content-[''] after:absolute after:-left-1.5 after:-top-[9px] after:h-3 after:w-[130px] after:rounded-[4px] after:bg-[#a9212e] after:content-[''] ${VARIANT_SHAPE_SCALE[variant]}`.trim()}
        >
          <span className="before:absolute before:-top-[39px] before:left-[25px] before:h-6 before:w-[38px] before:rotate-[20deg] before:rounded-[50%_50%_0_50%] before:border-8 before:border-[#f6dfc8] before:content-[''] after:absolute after:-top-[39px] after:left-[61px] after:h-6 after:w-[38px] after:-scale-x-100 after:rotate-[20deg] after:rounded-[50%_50%_0_50%] after:border-8 after:border-[#f6dfc8] after:content-['']" />
        </div>
      )}
    </div>
  );
}
