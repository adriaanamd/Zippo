import { DELIVERY_AREAS, DELIVERY_SLOTS } from "@/mock/wizard";

type DeliveryStepProps = {
  area: string;
  slot: string;
  onAreaChange: (area: string) => void;
  onSlotChange: (slot: string) => void;
};

export function DeliveryStep({ area, slot, onAreaChange, onSlotChange }: DeliveryStepProps) {
  return (
    <div>
      <span className="eyebrow">Mock delivery quote</span>
      <h2>Where and when should it arrive?</h2>
      <p className="form-intro">
        We’ll check sample availability for your preferred area and schedule.
      </p>
      <div className="form-grid">
        <label className="field-label">
          Recipient area
          <select value={area} onChange={(e) => onAreaChange(e.target.value)}>
            {DELIVERY_AREAS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>
        <label className="field-label">
          Date
          <input type="date" defaultValue="2026-12-03" />
        </label>
        <label className="field-label full">
          Address or landmark
          <input placeholder="Street, building, or nearby landmark" />
        </label>
      </div>
      <div className="slot-grid">
        {DELIVERY_SLOTS.map((item) => (
          <button
            className={slot === item.label ? "selected" : ""}
            onClick={() => onSlotChange(item.label)}
            key={item.label}
          >
            <strong>{item.label}</strong>
            <small>{item.note}</small>
          </button>
        ))}
      </div>
    </div>
  );
}
