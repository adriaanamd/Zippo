import { peso } from "@/lib/format/currency";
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
      <span className="eyebrow">One last look</span>
      <h2>Your gift request</h2>
      <p className="form-intro">
        We’ll filter available gifts, personalize the options, then check delivery feasibility.
      </p>
      <div className="review-list">
        <ReviewRow label="Occasion" value={occasion} onEdit={() => onEditStep(1)} />
        <ReviewRow label="Recipient" value={relationship} onEdit={() => onEditStep(2)} />
        <ReviewRow label="Product budget" value={peso(budget)} onEdit={() => onEditStep(3)} />
        <ReviewRow label="Delivery" value={`${area} · ${slot}`} onEdit={() => onEditStep(4)} />
      </div>
      <div className="promise">
        <CheckIcon />
        <div>
          <strong>Your budget is a hard limit.</strong>
          <span>No recommended item will cost more than {peso(budget)}.</span>
        </div>
      </div>
    </div>
  );
}
