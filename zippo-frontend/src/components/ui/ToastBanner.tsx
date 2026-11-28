import { CheckIcon } from "@/components/icons/CheckIcon";

export function ToastBanner({ message }: { message: string }) {
  if (!message) return null;
  return (
    <div
      className="fixed left-1/2 top-[18px] z-50 flex -translate-x-1/2 items-center gap-2 rounded-[9px] bg-[#173e2b] px-4 py-[11px] text-[10px] text-white shadow-[0_8px_25px_#0004] [&_svg]:w-3.5"
      role="status"
    >
      <CheckIcon />
      {message}
    </div>
  );
}
