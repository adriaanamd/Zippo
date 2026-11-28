"use client";

import { useRouter } from "next/navigation";

const STEPS = [
  ["01", "Tell us the occasion", "Share who it’s for, your budget, and the delivery window."],
  ["02", "Choose from three picks", "See a few available gifts with a clear reason for each."],
  ["03", "Schedule with confidence", "Review fees, choose who pays cash, and follow the delivery."],
] as const;

export function StepsSection() {
  const router = useRouter();

  return (
    <section className="steps-section" id="how">
      <div className="steps-intro">
        <span className="eyebrow light">Simple by design</span>
        <h2>
          From “I need a gift”
          <br />
          to ready in minutes.
        </h2>
        <p>
          Tell us about the moment. We’ll narrow a local catalog to a few clear, budget-safe
          choices.
        </p>
        <button className="button white" onClick={() => router.push("/app/gift")}>
          Start a gift request
        </button>
      </div>
      <div className="steps-list">
        {STEPS.map(([n, title, copy]) => (
          <div className="step" key={n}>
            <b>{n}</b>
            <div>
              <h3>{title}</h3>
              <p>{copy}</p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
