"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { OCCASION_OPTIONS, RELATIONSHIP_OPTIONS } from "@/lib/constants/zippo";
import { ApiClientError } from "@/lib/api/client";
import { useGiftSession } from "@/providers/GiftSessionProvider";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  panelClass,
} from "@/lib/styles/primitives";
import { ArrowIcon } from "@/components/icons/ArrowIcon";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { WizardProgress } from "@/components/wizard/WizardProgress";
import { WizardChoiceStep } from "@/components/wizard/WizardChoiceStep";
import { BudgetStep } from "@/components/wizard/BudgetStep";
import { DeliveryStep } from "@/components/wizard/DeliveryStep";
import { ReviewStep } from "@/components/wizard/ReviewStep";

export function GiftWizard() {
  const router = useRouter();
  const { submitGiftRequest } = useGiftSession();
  const { showNotice } = useNotice();
  const [step, setStep] = useState(1);
  const [occasion, setOccasion] = useState("Birthday");
  const [relationship, setRelationship] = useState("Close friend");
  const [budget, setBudget] = useState(700);
  const [area, setArea] = useState("East Bajac-Bajac");
  const [slot, setSlot] = useState("2:00–3:00 PM");
  const [address, setAddress] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [submitting, setSubmitting] = useState(false);
  const [formStartedAt] = useState(() => new Date().toISOString());

  const handleFinish = async () => {
    setSubmitting(true);
    try {
      await submitGiftRequest({
        occasion,
        relationship,
        budget,
        area,
        slot,
        address: address.trim() || undefined,
        formStartedAt,
      });
      router.push("/app/recommendations");
    } catch (err) {
      showNotice(
        err instanceof ApiClientError ? err.message : "Unable to load gift recommendations.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="grid grid-cols-[120px_1fr_150px] items-start text-center max-mobile:grid-cols-1">
        <button
          className="border-0 bg-transparent text-left text-[12px] text-muted max-mobile:absolute"
          onClick={() => (step > 1 ? setStep(step - 1) : router.push("/"))}
        >
          ← Back
        </button>
        <div>
          <span className={eyebrowClass()}>Thoughtful in a few details</span>
          <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
            Let’s find the right gift
          </h1>
        </div>
        <span className="flex items-center justify-end gap-1 text-[10px] text-forest max-mobile:hidden [&_svg]:w-[13px]">
          <CheckIcon /> Saved locally
        </span>
      </div>
      <WizardProgress step={step} />
      <div className={panelClass}>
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
            <label className={fieldLabelClass}>
              A few interests, if you’d like
              <input
                className={fieldInputClass}
                placeholder="e.g. flowers, chocolate, quiet mornings"
              />
            </label>
          </>
        )}
        {step === 3 && <BudgetStep budget={budget} onChange={setBudget} />}
        {step === 4 && (
          <DeliveryStep
            area={area}
            slot={slot}
            address={address}
            date={date}
            onAreaChange={setArea}
            onSlotChange={setSlot}
            onAddressChange={setAddress}
            onDateChange={setDate}
          />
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
        <div className="mt-9 flex items-center justify-between border-t border-line pt-[25px] max-mobile:gap-2">
          <button
            className={buttonClass({
              variant: "secondary",
              className: "max-mobile:p-[11px] max-mobile:text-[10px]",
            })}
            disabled={step === 1 || submitting}
            onClick={() => setStep(step - 1)}
          >
            Previous
          </button>
          <span className="text-[9px] text-muted max-mobile:hidden">Step {step} of 5</span>
          <button
            className={buttonClass({ className: "max-mobile:p-[11px] max-mobile:text-[10px]" })}
            disabled={submitting}
            onClick={() => (step < 5 ? setStep(step + 1) : void handleFinish())}
          >
            {step === 5 ? (submitting ? "Finding matches…" : "Find my gift") : "Continue"}{" "}
            <ArrowIcon />
          </button>
        </div>
      </div>
    </div>
  );
}
