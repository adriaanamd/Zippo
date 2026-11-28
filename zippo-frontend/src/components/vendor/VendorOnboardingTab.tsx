import { VENDOR_ONBOARDING_STEPS } from "@/mock/vendor";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  plainLinkClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function VendorOnboardingTab() {
  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Application status</span>
        <h2 className="mb-[7px] text-[23px]">Shop approved</h2>
        <div className="mt-5">
          {VENDOR_ONBOARDING_STEPS.map((step) => (
            <div
              className="relative grid grid-cols-[30px_1fr] gap-2.5 pb-5 before:absolute before:bottom-0 before:left-3.5 before:top-7 before:w-0.5 before:bg-[#cce0d3] before:content-[''] last:before:hidden"
              key={step.title}
            >
              <i className="grid h-[29px] w-[29px] place-items-center rounded-full bg-[#edf8f1] text-forest [&_svg]:w-[13px]">
                <CheckIcon />
              </i>
              <span className="flex flex-col text-[9px]">
                <strong>{step.title}</strong>
                <small className="mt-[3px] text-[8px] leading-[1.6] text-muted">{step.note}</small>
              </span>
            </div>
          ))}
        </div>
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Need help?</span>
        <h2 className="mb-[7px] text-[23px]">Vendor support</h2>
        <p className="mb-3 mt-[3px] text-[8px] leading-[1.6] text-muted">
          Review onboarding requirements in English or Filipino. Support actions are simulated.
        </p>
        <button className={buttonClass({ variant: "secondary", full: true })}>
          Open requirements
        </button>
        <button className={`${plainLinkClass} mx-auto mt-[15px] block`}>
          Makipag-ugnayan sa suporta
        </button>
      </aside>
    </div>
  );
}
