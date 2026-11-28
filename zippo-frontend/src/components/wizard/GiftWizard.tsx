"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { OCCASION_OPTIONS, RELATIONSHIP_OPTIONS } from "@/mock/wizard";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { WizardProgress } from "@/components/wizard/WizardProgress";
import { WizardChoiceStep } from "@/components/wizard/WizardChoiceStep";
import { BudgetStep } from "@/components/wizard/BudgetStep";
import { DeliveryStep } from "@/components/wizard/DeliveryStep";
import { ReviewStep } from "@/components/wizard/ReviewStep";

export function GiftWizard() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [occasion, setOccasion] = useState("Birthday");
  const [relationship, setRelationship] = useState("Close friend");
  const [budget, setBudget] = useState(700);
  const [area, setArea] = useState("East Bajac-Bajac");
  const [slot, setSlot] = useState("2:00–3:00 PM");

  return (
    <div className="wizard-page">
      <div className="wizard-top">
        <button
          className="back-link"
          onClick={() => (step > 1 ? setStep(step - 1) : router.push("/"))}
        >
          ← Back
        </button>
        <div>
          <span className="eyebrow">Thoughtful in a few details</span>
          <h1>Let’s find the right gift</h1>
        </div>
        <span className="save-status">
          <CheckIcon /> Saved locally
        </span>
      </div>
      <WizardProgress step={step} />
      <div className="wizard-card">
        {step === 1 && (
          <WizardChoiceStep
            title="What’s the occasion?"
            subtitle="Choose the moment that best fits."
            options={OCCASION_OPTIONS}
            value={occasion}
            onChange={setOccasion}
          />
        )}
        {step === 2 && (
          <>
            <WizardChoiceStep
              title="Who are we celebrating?"
              subtitle="A little context helps us make better suggestions."
              options={RELATIONSHIP_OPTIONS}
              value={relationship}
              onChange={setRelationship}
            />
            <label className="field-label">
              A few interests, if you’d like
              <input placeholder="e.g. flowers, chocolate, quiet mornings" />
            </label>
          </>
        )}
        {step === 3 && <BudgetStep budget={budget} onChange={setBudget} />}
        {step === 4 && (
          <DeliveryStep area={area} slot={slot} onAreaChange={setArea} onSlotChange={setSlot} />
        )}
        {step === 5 && (
          <ReviewStep
            occasion={occasion}
            relationship={relationship}
            budget={budget}
            area={area}
            slot={slot}
            onEditStep={setStep}
          />
        )}
        <div className="wizard-actions">
          <button
            className="button secondary"
            disabled={step === 1}
            onClick={() => setStep(step - 1)}
          >
            Previous
          </button>
          <span>Step {step} of 5</span>
          <button
            className="button"
            onClick={() => (step < 5 ? setStep(step + 1) : router.push("/app/recommendations"))}
          >
            {step === 5 ? "Find my gift" : "Continue"} <ArrowIcon />
          </button>
        </div>
      </div>
    </div>
  );
}
