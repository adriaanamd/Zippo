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
  const [saving, setSaving] = useState(false);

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
            M2 exploration rate (%)
            <input
              className={fieldInputClass}
              type="number"
              value={epsilonPct}
              onChange={(e) => setEpsilonPct(Number(e.target.value))}
            />
          </label>
        </div>
        <button
          className={buttonClass({ className: "mt-[25px]" })}
          disabled={saving}
          onClick={() => void handlePublish()}
        >
          {saving ? "Publishing…" : "Save new version"}
        </button>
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
