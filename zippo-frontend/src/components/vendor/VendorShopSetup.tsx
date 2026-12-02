"use client";

import { useState, type FormEvent } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { DeliveryMap } from "@/components/ui/DeliveryMap";

export function VendorShopSetup({ onCreated }: { onCreated: () => Promise<void> }) {
  const { showNotice } = useNotice();
  const [shopName, setShopName] = useState("");
  const [area, setArea] = useState("East Bajac-Bajac");
  const [addressLine, setAddressLine] = useState("");
  const [description, setDescription] = useState("");
  const [hourlyCapacity, setHourlyCapacity] = useState(6);
  const [lat, setLat] = useState(14.835);
  const [lng, setLng] = useState(120.283);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!shopName.trim() || !addressLine.trim()) {
      showNotice("Enter your shop name and street address.");
      return;
    }
    setSubmitting(true);
    try {
      await apiFetch("/v1/vendor/profile", {
        method: "POST",
        body: JSON.stringify({
          shop_name: shopName.trim(),
          description: description.trim(),
          area: area.trim(),
          address_line: addressLine.trim(),
          lat,
          lng,
          hourly_capacity: hourlyCapacity,
          is_local: true,
        }),
      });
      showNotice("Shop registered! Upload your verification documents next.");
      await onCreated();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Unable to register shop.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className={dataCardClass}>
      <span className={eyebrowClass()}>Vendor onboarding</span>
      <h1 className="mb-2 font-serif text-[32px] font-normal">Register your local shop</h1>
      <p className="mb-5 text-[11px] text-muted">
        Complete your shop details and pin your pickup location so ops can review your application.
      </p>
      <form onSubmit={handleSubmit}>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Shop name
            <input
              className={fieldInputClass}
              required
              value={shopName}
              onChange={(e) => setShopName(e.target.value)}
              placeholder="e.g. Aling Mila's Bakehouse"
            />
          </label>
          <label className={fieldLabelClass}>
            Barangay / Area
            <input
              className={fieldInputClass}
              required
              value={area}
              onChange={(e) => setArea(e.target.value)}
            />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Street address
            <input
              className={fieldInputClass}
              required
              value={addressLine}
              onChange={(e) => setAddressLine(e.target.value)}
              placeholder="12 Rizal Ave, East Bajac-Bajac"
            />
          </label>
          <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            Shop description
            <textarea
              className={`${fieldInputClass} min-h-[84px]`}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Tell buyers what you bake, craft, or curate."
            />
          </label>
          <label className={fieldLabelClass}>
            Orders per hour capacity
            <input
              className={fieldInputClass}
              type="number"
              min={1}
              value={hourlyCapacity}
              onChange={(e) => setHourlyCapacity(Math.max(1, Number(e.target.value)))}
            />
          </label>
          <div className={fieldLabelClass}>
            Pin coordinates
            <input
              className={fieldInputClass}
              readOnly
              value={`${lat.toFixed(5)}, ${lng.toFixed(5)}`}
            />
          </div>
          <div className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
            <span>Pin your pickup spot on the map</span>
            <div className="mt-1.5">
              <DeliveryMap
                variant="picker"
                center={[lat, lng]}
                zoom={15}
                pins={[
                  {
                    label: "S",
                    title: shopName || "Your shop",
                    subtitle: "Drag pin or click map",
                    lat,
                    lng,
                    tone: "ochre",
                    draggable: true,
                    onDragEnd: (nextLat, nextLng) => {
                      setLat(nextLat);
                      setLng(nextLng);
                    },
                  },
                ]}
                onMapClick={(nextLat, nextLng) => {
                  setLat(nextLat);
                  setLng(nextLng);
                }}
                badge="Click map or drag S pin"
              />
            </div>
          </div>
        </div>
        <button
          className={buttonClass({ className: "mt-6" })}
          disabled={submitting}
          type="submit"
        >
          {submitting ? "Registering shop…" : "Create shop profile"}
        </button>
      </form>
    </section>
  );
}
