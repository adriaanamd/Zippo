import { ADMIN_INTELLIGENCE_MODULES } from "@/mock/admin";
import { buttonClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";

export function IntelligenceBoardTab() {
  return (
    <div className="grid grid-cols-3 gap-[18px] max-tablet:grid-cols-1">
      {ADMIN_INTELLIGENCE_MODULES.map((mod) => (
        <section className={dataCardClass} key={mod.code}>
          <span className="float-right grid h-[38px] w-[38px] place-items-center rounded-[9px] bg-rose font-extrabold text-burgundy">
            {mod.code}
          </span>
          <span className={eyebrowClass()}>Version 1.4 demo</span>
          <h2 className="mb-[7px] text-[23px]">{mod.title}</h2>
          <div className="my-5 font-serif text-[35px] text-burgundy">{mod.value}</div>
          <p className="mb-3 text-[10px] text-muted">{mod.note}</p>
          <div className="flex justify-between border-t border-line py-3 text-[9px]">
            <span>Last run latency</span>
            <strong>{mod.latency}</strong>
          </div>
          <div className="flex justify-between border-t border-line py-3 text-[9px]">
            <span>Budget violations</span>
            <strong className="text-forest">0</strong>
          </div>
          <button
            className={buttonClass({
              variant: "secondary",
              full: true,
              size: "xs",
              className: "mt-3",
            })}
          >
            Inspect latest run
          </button>
        </section>
      ))}
    </div>
  );
}
