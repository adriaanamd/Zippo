import type { Role } from "@/types/role";
import { DEMO_ACCOUNTS } from "@/lib/auth/demoAccounts";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

export function DemoAccountSelector({
  onSelect,
}: {
  onSelect: (href: string, role?: Role) => void;
}) {
  return (
    <>
      <div className="mb-3.5 mt-[25px] flex items-center gap-3 text-[8px] uppercase tracking-[0.08em] text-[#8b8b8b] before:h-px before:flex-1 before:bg-line before:content-[''] after:h-px after:flex-1 after:bg-line after:content-['']">
        <span>or use a demo account</span>
      </div>
      <div className="grid grid-cols-2 gap-2 max-mobile:grid-cols-1">
        {DEMO_ACCOUNTS.map((account) => (
          <button
            className="grid grid-cols-[32px_1fr_15px] items-center gap-[9px] rounded-[10px] border border-line bg-white p-2.5 text-left transition duration-200 hover:-translate-y-px hover:border-[#d7adb1] hover:bg-rose max-mobile:p-[11px] [&_svg]:w-[13px] [&_svg]:text-burgundy"
            onClick={() => onSelect(account.href, account.role)}
            key={account.role}
            type="button"
          >
            <span className="grid h-[30px] w-[30px] place-items-center rounded-[8px] bg-burgundy text-[11px] font-extrabold text-white">
              {account.initials}
            </span>
            <div className="flex min-w-0 flex-col">
              <strong className="text-[10px]">{account.title}</strong>
              <small className="mt-0.5 truncate text-[7px] text-muted">{account.copy}</small>
            </div>
            <ArrowIcon />
          </button>
        ))}
      </div>
    </>
  );
}
