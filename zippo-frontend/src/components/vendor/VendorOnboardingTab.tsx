import { VENDOR_ONBOARDING_STEPS } from "@/mock/vendor";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function VendorOnboardingTab() {
  return (
    <div className="settings-layout">
      <section className="data-card">
        <span className="eyebrow">Application status</span>
        <h2>Shop approved</h2>
        <div className="onboarding-progress">
          {VENDOR_ONBOARDING_STEPS.map((step) => (
            <div className="done" key={step.title}>
              <i>
                <CheckIcon />
              </i>
              <span>
                <strong>{step.title}</strong>
                <small>{step.note}</small>
              </span>
            </div>
          ))}
        </div>
      </section>
      <aside className="data-card">
        <span className="eyebrow">Need help?</span>
        <h2>Vendor support</h2>
        <p className="muted-copy">
          Review onboarding requirements in English or Filipino. Support actions are simulated.
        </p>
        <button className="button secondary full">Open requirements</button>
        <button className="plain-link auth-center">Makipag-ugnayan sa suporta</button>
      </aside>
    </div>
  );
}
