"use client";

import { useEffect, useState } from "react";
import { apiFetch, type CatalogSummary } from "@/lib/api/client";
import { DELIVERY_SLOTS } from "@/lib/constants/zippo";
import { eyebrowClass, fieldInputClass, fieldLabelClass } from "@/lib/styles/primitives";

type DeliveryStepProps = {
  area: string;
  slot: string;
  address: string;
  date: string;
  onAreaChange: (area: string) => void;
  onSlotChange: (slot: string) => void;
  onAddressChange: (address: string) => void;
  onDateChange: (date: string) => void;
};

export function DeliveryStep({
  area,
  slot,
  address,
  date,
  onAreaChange,
  onSlotChange,
  onAddressChange,
  onDateChange,
}: DeliveryStepProps) {
  const [areas, setAreas] = useState<string[]>([]);

  useEffect(() => {
    void apiFetch<CatalogSummary>("/v1/catalog/summary")
      .then((res) => {
        if (res.areas.length > 0) {
          setAreas(res.areas);
          if (!res.areas.includes(area)) {
            onAreaChange(res.areas[0]);
          }
        }
      })
      .catch(() => setAreas([]));
  }, [area, onAreaChange]);

  const areaOptions = areas.length > 0 ? areas : [area];

  return (
    <div>
      <span className={eyebrowClass()}>Delivery window</span>
      <h2 className="mb-[7px] text-[23px]">Where and when should it arrive?</h2>
      <p className="mb-[27px] text-[13px] text-muted">
        We’ll check live rider and shop availability for your preferred area and schedule.
      </p>
      <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
        <label className={fieldLabelClass}>
          Recipient area
          <select
            className={fieldInputClass}
            value={area}
            onChange={(e) => onAreaChange(e.target.value)}
          >
            {areaOptions.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </label>
        <label className={fieldLabelClass}>
          Date
          <input
            className={fieldInputClass}
            type="date"
            value={date}
            onChange={(e) => onDateChange(e.target.value)}
          />
        </label>
        <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
          Address or landmark
          <input
            className={fieldInputClass}
            value={address}
            onChange={(e) => onAddressChange(e.target.value)}
            placeholder="Street, building, or nearby landmark"
          />
        </label>
      </div>
      <div className="mt-[25px] grid grid-cols-3 gap-2.5 max-mobile:grid-cols-1">
        {DELIVERY_SLOTS.map((item) => (
          <button
            type="button"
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
