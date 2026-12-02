"use client";

import { useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminConfigVersionDTO } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";

export function AdminConfigurationTab({
  versions,
  onRefresh,
}: {
  versions: AdminConfigVersionDTO[];
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const latestPayload = versions[0]?.payload ?? {};
  const [versionTag, setVersionTag] = useState(() => `v1.${versions.length + 4}`);
  const [offerTimeout, setOfferTimeout] = useState<number>(
    Number(latestPayload.offer_timeout_seconds ?? 45),
  );
  const [codCapPhp, setCodCapPhp] = useState<number>(
    Math.round(Number(latestPayload.cod_cap_centavos ?? 150000) / 100),
  );
  const [serviceFeePhp, setServiceFeePhp] = useState<number>(
    Math.round(Number(latestPayload.service_fee_centavos ?? 1500) / 100),
  );
  const [commissionPct, setCommissionPct] = useState<number>(
    Number(latestPayload.commission_pct ?? 12),
  );
  const [riderCapPhp, setRiderCapPhp] = useState<number>(
    Math.round(Number(latestPayload.rider_cash_cap_centavos ?? 500000) / 100),
  );
  const [epsilonPct, setEpsilonPct] = useState<number>(
    Number(latestPayload.m2_epsilon_pct ?? 10),
  );
  const feeRules = (latestPayload.delivery_fee_rules ?? {}) as Record<string, unknown>;
  const [strikeBlockAfter, setStrikeBlockAfter] = useState<number>(
    Number(latestPayload.cod_strike_block_after ?? 3),
  );
  const [deliveryBasePhp, setDeliveryBasePhp] = useState<number>(
    Math.round(Number(feeRules.base_fee_centavos ?? 6000) / 100),
  );
  const [distanceStepKm, setDistanceStepKm] = useState<number>(
    Number(feeRules.distance_step_km ?? 2),
  );
  const [distanceStepFeePhp, setDistanceStepFeePhp] = useState<number>(
    Math.round(Number(feeRules.distance_step_fee_centavos ?? 1000) / 100),
  );
  const [peakSurchargePhp, setPeakSurchargePhp] = useState<number>(
    Math.round(Number(feeRules.peak_surcharge_centavos ?? 1500) / 100),
  );
  const [peakStartHour, setPeakStartHour] = useState<number>(
    Number(feeRules.peak_start_hour ?? 17),
  );
  const [peakEndHour, setPeakEndHour] = useState<number>(
    Number(feeRules.peak_end_hour ?? 20),
  );
  const initialWeights = (latestPayload.m1_weights ?? {}) as Record<string, unknown>;
  const [m1Weights, setM1Weights] = useState({
    w_occasion: Number(initialWeights.w_occasion ?? 0.35),
    w_recipient: Number(initialWeights.w_recipient ?? 0.25),
    w_tier: Number(initialWeights.w_tier ?? 0.15),
    w_local: Number(initialWeights.w_local ?? 0.15),
    w_freshness: Number(initialWeights.w_freshness ?? 0.1),
  });
  const [saving, setSaving] = useState(false);
  const m1WeightTotal = Object.values(m1Weights).reduce((sum, weight) => sum + weight, 0);

  const handlePublish = async () => {
    if (!versionTag.trim()) return;
    setSaving(true);
    try {
      await apiFetch("/v1/admin/config/versions", {
        method: "POST",
        body: JSON.stringify({
          version_tag: versionTag.trim(),
          payload: {
            offer_timeout_seconds: offerTimeout,
            cod_cap_centavos: Math.round(codCapPhp * 100),
            service_fee_centavos: Math.round(serviceFeePhp * 100),
            commission_pct: commissionPct,
            rider_cash_cap_centavos: Math.round(riderCapPhp * 100),
            m2_epsilon_pct: epsilonPct,
            cod_strike_block_after: strikeBlockAfter,
            m1_weights: m1Weights,
            delivery_fee_rules: {
              base_fee_centavos: Math.round(deliveryBasePhp * 100),
              distance_step_km: distanceStepKm,
              distance_step_fee_centavos: Math.round(distanceStepFeePhp * 100),
              peak_surcharge_centavos: Math.round(peakSurchargePhp * 100),
              peak_start_hour: peakStartHour,
              peak_end_hour: peakEndHour,
            },
          },
        }),
      });
      showNotice(`Published config ${versionTag}.`);
      await onRefresh();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to publish config.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={settingsLayoutClass}>
      <section className={dataCardClass}>
        <span className={eyebrowClass()}>Versioned configuration</span>
        <h2 className="mb-[7px] text-[23px]">Marketplace controls</h2>
        <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
          <label className={fieldLabelClass}>
            Version tag
            <input
              className={fieldInputClass}
              value={versionTag}
              onChange={(e) => setVersionTag(e.target.value)}
            />
          </label>
          <label className={fieldLabelClass}>
            Vendor commission (%)
            <input
              className={fieldInputClass}
              type="number"
              value={commissionPct}
              onChange={(e) => setCommissionPct(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Service fee (PHP)
            <input
              className={fieldInputClass}
              type="number"
              value={serviceFeePhp}
              onChange={(e) => setServiceFeePhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Rider offer timeout (seconds)
            <input
              className={fieldInputClass}
              type="number"
              value={offerTimeout}
              onChange={(e) => setOfferTimeout(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Rider cash limit (PHP)
            <input
              className={fieldInputClass}
              type="number"
              value={riderCapPhp}
              onChange={(e) => setRiderCapPhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            New buyer COD limit (PHP)
            <input
              className={fieldInputClass}
              type="number"
              value={codCapPhp}
              onChange={(e) => setCodCapPhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            COD strike block threshold
            <input
              className={fieldInputClass}
              type="number"
              min={1}
              max={10}
              step={1}
              value={strikeBlockAfter}
              onChange={(e) => setStrikeBlockAfter(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            M2 exploration rate (%)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              max={25}
              step={1}
              value={epsilonPct}
              onChange={(e) => setEpsilonPct(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Default delivery base fee (PHP)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              step={1}
              value={deliveryBasePhp}
              onChange={(e) => setDeliveryBasePhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Distance fee band (km)
            <input
              className={fieldInputClass}
              type="number"
              min={0.5}
              step={0.5}
              value={distanceStepKm}
              onChange={(e) => setDistanceStepKm(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Fee per distance band (PHP)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              step={1}
              value={distanceStepFeePhp}
              onChange={(e) => setDistanceStepFeePhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Peak window surcharge (PHP)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              step={1}
              value={peakSurchargePhp}
              onChange={(e) => setPeakSurchargePhp(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Peak start hour (24-hour)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              max={23}
              step={1}
              value={peakStartHour}
              onChange={(e) => setPeakStartHour(Number(e.target.value))}
            />
          </label>
          <label className={fieldLabelClass}>
            Peak end hour (24-hour)
            <input
              className={fieldInputClass}
              type="number"
              min={0}
              max={23}
              step={1}
              value={peakEndHour}
              onChange={(e) => setPeakEndHour(Number(e.target.value))}
            />
          </label>
          {(
            [
              ["w_occasion", "M1 occasion match"],
              ["w_recipient", "M1 recipient match"],
              ["w_tier", "M1 tier fit"],
              ["w_local", "M1 local vendor bonus"],
              ["w_freshness", "M1 freshness"],
            ] as const
          ).map(([key, label]) => (
            <label className={fieldLabelClass} key={key}>
              {label} weight (0–1)
              <input
                className={fieldInputClass}
                type="number"
                min={0}
                max={1}
                step={0.01}
                value={m1Weights[key]}
                onChange={(e) =>
                  setM1Weights((current) => ({ ...current, [key]: Number(e.target.value) }))
                }
              />
            </label>
          ))}
        </div>
        <button
          className={buttonClass({ className: "mt-[25px]" })}
          disabled={saving || Math.abs(m1WeightTotal - 1) > 0.01}
          onClick={() => void handlePublish()}
        >
          {saving ? "Publishing…" : "Save new version"}
        </button>
        {Math.abs(m1WeightTotal - 1) > 0.01 && (
          <p className="mt-2 text-[9px] text-crimson">
            M1 weights must add up to 1. Current total: {m1WeightTotal.toFixed(2)}.
          </p>
        )}
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Version history</span>
        <h2 className="mb-[7px] text-[23px]">Recent changes</h2>
        {versions.length === 0 ? (
          <p className="text-[10px] text-muted">No published config versions yet.</p>
        ) : (
          versions.map((item) => (
            <div
              className="grid grid-cols-[60px_1fr] border-b border-line py-3.5"
              key={item.version_tag}
            >
              <strong className="text-burgundy">{item.version_tag}</strong>
              <div className="flex flex-col text-[8px]">
                <span>
                  {item.actor_name} · {new Date(item.created_at).toLocaleDateString()}
                </span>
                <small className="mt-1 text-muted">{JSON.stringify(item.payload)}</small>
              </div>
            </div>
          ))
        )}
      </aside>
    </div>
  );
}
