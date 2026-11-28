import { peso } from "@/lib/format/currency";
import { eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { ReviewRow } from "@/components/wizard/ReviewRow";

type ReviewStepProps = {
  occasion: string;
  relationship: string;
  budget: number;
  area: string;
  slot: string;
  onEditStep: (step: number) => void;
};

export function ReviewStep({
  occasion,
  relationship,
  budget,
  area,
  slot,
  onEditStep,
}: ReviewStepProps) {
  return (
    <div>
      <span className={eyebrowClass()}>One last look</span>
      <h2 className="mb-[7px] text-[23px]">Your gift request</h2>
      <p className="mb-[27px] text-[13px] text-muted">
        We’ll filter available gifts, personalize the options, then check delivery feasibility.
      </p>
      <div className="border-t border-line">
        <ReviewRow label="Occasion" value={occasion} onEdit={() => onEditStep(1)} />
        <ReviewRow label="Recipient" value={relationship} onEdit={() => onEditStep(2)} />
        <ReviewRow label="Product budget" value={peso(budget)} onEdit={() => onEditStep(3)} />
        <ReviewRow label="Delivery" value={`${area} · ${slot}`} onEdit={() => onEditStep(4)} />
      </div>
      <div className="mt-[22px] flex items-center gap-3 rounded-[10px] bg-[#f0f8f3] p-3.5 text-forest">
        <CheckIcon />
        <div className="flex flex-col text-[11px]">
          <strong>Your budget is a hard limit.</strong>
          <span className="mt-0.5 text-[#4f6e5b]">
            No recommended item will cost more than {peso(budget)}.
          </span>
        </div>
      </div>
    </div>
  );
}
