"use client";

import { NavIcon } from "@/components/icons/NavIcon";

type PortalShellProps = {
  portal: string;
  nav: string[];
  navLabels?: Record<string, string>;
  children: React.ReactNode;
  mobile?: boolean;
  active?: string;
  onNav?: (item: string) => void;
};

export function PortalShell({ portal, nav, navLabels, children, active, onNav }: PortalShellProps) {
  return (
    <div className="grid min-h-[calc(100vh-74px)] grid-cols-[220px_1fr] max-tablet:grid-cols-[72px_1fr] max-mobile:block">
      <aside className="flex flex-col border-r border-line bg-white px-3.5 pb-5 pt-[26px] max-tablet:px-2.5 max-tablet:py-5 max-mobile:fixed max-mobile:inset-x-0 max-mobile:bottom-0 max-mobile:z-[1000] max-mobile:h-[66px] max-mobile:border-0 max-mobile:border-t max-mobile:border-line max-mobile:bg-white max-mobile:p-1.5">
        <div className="mb-3.5 flex flex-col border-b border-[#f0eceb] px-3 pb-6 max-tablet:hidden">
          <span className="text-[14px] font-extrabold text-burgundy">{portal}</span>
          <small className="mt-[3px] text-[9px] text-muted">Workspace</small>
        </div>
        <nav className="grid gap-[3px] max-mobile:flex max-mobile:justify-start max-mobile:overflow-x-auto">
          {nav.map((item, i) => {
            const isActive = active ? active === item : i === 0;
            return (
              <button
                className={`flex min-h-[42px] items-center gap-[11px] rounded-[9px] border-0 px-2.5 py-2 text-left hover:bg-[#faf5f5] hover:text-burgundy max-tablet:justify-center max-tablet:p-2 max-mobile:min-w-[68px] max-mobile:flex-col max-mobile:gap-[1px] max-mobile:p-[3px] max-mobile:text-[7px] max-mobile:shadow-none ${
                  isActive
                    ? "bg-rose font-bold text-burgundy shadow-[inset_3px_0_0_var(--color-burgundy)]"
                    : "bg-transparent text-[#525252]"
                }`}
                onClick={() => onNav?.(item)}
                key={item}
              >
                <i
                  className={`grid h-[27px] w-[27px] place-items-center rounded-[6px] bg-transparent text-[9px] font-extrabold not-italic max-mobile:h-[23px] max-mobile:w-[23px] [&_svg]:h-4 [&_svg]:w-4 [&_svg]:stroke-[1.7] ${
                    isActive ? "text-burgundy" : "text-[#7a7474]"
                  }`}
                >
                  <NavIcon index={i} />
                </i>
                <span className="text-[10px] max-tablet:hidden max-mobile:block max-mobile:whitespace-nowrap max-mobile:text-[6px]">
                  {navLabels?.[item] ?? item}
                </span>
              </button>
            );
          })}
        </nav>
        <div className="mt-auto flex flex-col rounded-[9px] bg-warm p-[13px] text-[9px] max-tablet:hidden">
          <strong>Live workspace</strong>
          <span className="mt-1 leading-[1.4] text-muted">Connected to ZIPPO API · PostgreSQL</span>
        </div>
      </aside>
      <div className="relative z-0 isolate min-w-0 px-[clamp(24px,4vw,55px)] pb-20 pt-[38px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-7">
        {children}
      </div>
    </div>
  );
}
