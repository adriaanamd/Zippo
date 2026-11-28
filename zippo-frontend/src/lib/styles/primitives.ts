type ButtonVariant = "primary" | "secondary" | "white";
type ButtonSize = "md" | "small" | "large" | "compact" | "xs";

type ButtonClassOptions = {
  variant?: ButtonVariant;
  size?: ButtonSize;
  full?: boolean;
  className?: string;
};

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary: "border-burgundy bg-burgundy text-white hover:border-crimson hover:bg-crimson",
  secondary: "border-burgundy bg-white text-burgundy hover:border-crimson hover:bg-rose",
  white: "border-white bg-white text-burgundy hover:border-rose hover:bg-rose",
};

const BUTTON_SIZES: Record<ButtonSize, string> = {
  md: "px-[18px] py-3",
  small: "px-[15px] py-2.5 text-[13px]",
  large: "px-[22px] py-[15px]",
  compact: "px-[11px] py-2 text-[9px]",
  xs: "p-[9px] text-[9px]",
};

/** Returns Tailwind classes for Zippo action buttons. */
export function buttonClass({
  variant = "primary",
  size = "md",
  full = false,
  className = "",
}: ButtonClassOptions = {}): string {
  return [
    "inline-flex items-center justify-center gap-[9px] rounded-[10px] border font-bold transition duration-200 hover:-translate-y-px disabled:cursor-not-allowed disabled:transform-none disabled:opacity-40",
    BUTTON_VARIANTS[variant],
    BUTTON_SIZES[size],
    full ? "w-full" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");
}

/** Returns Tailwind classes for section eyebrow labels. */
export function eyebrowClass(light = false): string {
  return [
    "mb-[11px] block text-[11px] font-extrabold uppercase tracking-[0.15em]",
    light ? "text-[#ffd9dd]" : "text-burgundy",
  ].join(" ");
}

export const plainLinkClass = "border-0 bg-transparent px-0 py-1 font-semibold text-burgundy underline";

export const textButtonClass =
  "inline-flex items-center gap-2 border-0 bg-transparent p-0 font-bold text-burgundy";

export const fieldLabelClass =
  "mt-[22px] flex flex-col gap-2 text-[11px] font-bold text-[#3d3d3d]";

export const fieldInputClass =
  "resize-y rounded-[9px] border border-[#dcd9d8] bg-white p-[13px] text-ink";

export const checkRowClass =
  "mt-5 flex items-center gap-[9px] text-[10px] text-[#4c4c4c] [&_input]:accent-burgundy";

export const dataCardClass = "min-w-0 rounded-[12px] border border-line bg-white p-[22px]";

export const panelClass =
  "rounded-[16px] border border-line bg-white p-11 shadow-[0_9px_35px_rgba(60,30,30,0.06)] max-mobile:px-[18px] max-mobile:py-6";

export const cardHeadingClass = "mb-[18px] flex items-start justify-between";

export const cardHeadingActionClass = "border-0 bg-transparent text-[9px] font-bold text-burgundy";

export const countBadgeClass = "rounded-full bg-burgundy px-2 py-[5px] text-[8px] text-white";

export const rowActionClass = "border-0 bg-transparent p-1.5 text-[9px] font-extrabold text-burgundy";

export const searchInputClass =
  "min-w-[210px] rounded-[8px] border border-line bg-white px-3 py-2.5 text-[9px] text-ink max-mobile:w-full";

export const workspaceToolbarClass =
  "mb-4 flex items-center justify-between gap-4 max-mobile:flex-col max-mobile:items-stretch";

export const segmentedGroupClass =
  "inline-flex flex-wrap gap-[3px] rounded-[9px] bg-[#eeeae9] p-[3px] max-mobile:flex-nowrap max-mobile:overflow-x-auto";

/** Returns Tailwind classes for segmented filter buttons. */
export function segmentedButtonClass(active: boolean): string {
  return [
    "rounded-[7px] border-0 px-3 py-2 text-[8px] font-bold max-mobile:whitespace-nowrap",
    active ? "bg-white text-burgundy shadow-[0_1px_5px_#5b252512]" : "bg-transparent text-[#696363]",
  ].join(" ");
}

export const responsiveTableClass = "w-full overflow-x-auto";

export const tableHeadClass =
  "grid items-center gap-2.5 rounded-[7px] bg-[#faf8f7] px-1 py-[9px] text-[8px] text-muted";

export const tableRowClass =
  "grid items-center gap-2 border-b border-line px-1 py-[13px] text-[9px]";

export const settingsLayoutClass =
  "grid grid-cols-[1.35fr_0.65fr] items-start gap-[18px] max-tablet:grid-cols-1";

export const preferenceRowClass =
  "flex items-center justify-between gap-[15px] border-b border-line py-[13px] text-[9px] [&_input]:accent-burgundy";

export const documentRowClass =
  "flex items-start gap-2.5 border-b border-line py-3 [&_svg]:w-[15px] [&_svg]:text-forest";

export const drawerClass =
  "fixed inset-y-0 right-0 z-40 flex w-[min(520px,100vw)] flex-col justify-between overflow-y-auto bg-white px-[34px] pb-7 pt-[42px] shadow-[-20px_0_60px_#25101022] animate-drawer-in before:pointer-events-none before:fixed before:inset-y-0 before:left-0 before:right-[min(520px,100vw)] before:bg-[#1f0b0b5e] max-mobile:px-5 max-mobile:pb-5 max-mobile:pt-[30px] max-mobile:before:hidden";

export const drawerActionsClass = "relative z-[1] flex justify-end gap-2 pt-[25px]";

export const sectionHeadingClass =
  "mb-[34px] flex items-end justify-between gap-[30px] max-mobile:flex-col max-mobile:items-start";
