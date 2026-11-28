import { DELIVERY_AREAS, DELIVERY_SLOTS } from "@/mock/wizard";
import { eyebrowClass, fieldInputClass, fieldLabelClass } from "@/lib/styles/primitives";

type DeliveryStepProps = {
  area: string;
  slot: string;
  onAreaChange: (area: string) => void;
  onSlotChange: (slot: string) => void;
};

export function DeliveryStep({ area, slot, onAreaChange, onSlotChange }: DeliveryStepProps) {
  return (
    <div>
      <span className={eyebrowClass()}>Mock delivery quote</span>
      <h2 className="mb-[7px] text-[23px]">Where and when should it arrive?</h2>
      <p className="mb-[27px] text-[13px] text-muted">
        We’ll check sample availability for your preferred area and schedule.
      </p>
      <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
        <label className={fieldLabelClass}>
          Recipient area
          <select
            className={fieldInputClass}
            value={area}
            onChange={(e) => onAreaChange(e.target.value)}
          >
            {DELIVERY_AREAS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>
        <label className={fieldLabelClass}>
          Date
          <input className={fieldInputClass} type="date" defaultValue="2026-12-03" />
        </label>
        <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
          Address or landmark
          <input className={fieldInputClass} placeholder="Street, building, or nearby landmark" />
        </label>
      </div>
      <div className="mt-[25px] grid grid-cols-3 gap-2.5 max-mobile:grid-cols-1">
        {DELIVERY_SLOTS.map((item) => (
          <button
            className={`rounded-[10px] border p-[13px] text-left ${
              slot === item.label ? "border-burgundy bg-rose text-burgundy" : "border-line bg-white"
            }`}
            onClick={() => onSlotChange(item.label)}
            key={item.label}
          >
            <strong className="block text-[11px]">{item.label}</strong>
            <small className="mt-[5px] block text-[9px] text-muted">{item.note}</small>
          </button>
        ))}
      </div>
    </div>
  );
}
