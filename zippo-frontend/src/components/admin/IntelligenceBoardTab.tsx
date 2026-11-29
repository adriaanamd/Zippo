"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { useNotice } from "@/providers/NoticeProvider";
import { buttonClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";

type AdminIntelligencePayload = {
  config_version: string;
  runs_count: number;
  latest_run: {
    id: string;
    config_version: string;
    m1_candidate_count: number;
    m1_latency_ms: number;
    m2_latency_ms: number;
    degraded_fallback: boolean;
    created_at: string;
  } | null;
  active_zones_count: number;
  online_riders_count: number;
  feature_flags: Array<{
    key: string;
    enabled: boolean;
    payload: Record<string, unknown>;
  }>;
};

export function IntelligenceBoardTab() {
  const { showNotice } = useNotice();
  const [data, setData] = useState<AdminIntelligencePayload | null>(null);
  const [loading, setLoading] = useState(true);

  const loadIntel = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiFetch<AdminIntelligencePayload>("/v1/admin/intelligence");
      setData(res);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadIntel();
  }, [loadIntel]);

  const toggleFlag = async (key: string, enabled: boolean) => {
    try {
      await apiFetch(`/v1/admin/feature-flags/${encodeURIComponent(key)}`, {
        method: "PUT",
        body: JSON.stringify({ enabled }),
      });
      showNotice(`Feature flag ${key} ${enabled ? "enabled" : "disabled"}.`);
      await loadIntel();
    } catch (err) {
      showNotice(err instanceof ApiClientError ? err.message : "Failed to update feature flag.");
    }
  };

  if (loading && !data) {
    return <p className="text-[12px] text-muted">Loading intelligence metrics…</p>;
  }

  const latest = data?.latest_run ?? null;
  const m2Flag = data?.feature_flags.find((f) => f.key === "m2.content_recommender");

  const modules = [
    {
      code: "M1",
      title: "M1 · Filter",
      value: latest ? `${latest.m1_candidate_count} candidates` : `${data?.runs_count ?? 0} runs`,
      note: "Hard budget-safe SQL + constraint filter",
      latency: latest ? `${latest.m1_latency_ms.toFixed(1)} ms` : "—",
    },
    {
      code: "M2",
      title: "M2 · Recommend",
      value: m2Flag?.enabled ? "Active" : "Paused",
      note: `${data?.runs_count ?? 0} logged recommendation runs`,
      latency: latest ? `${latest.m2_latency_ms.toFixed(1)} ms` : "—",
    },
    {
      code: "M3",
      title: "M3 · Deliver",
      value: `${data?.online_riders_count ?? 0} online riders`,
      note: `${data?.active_zones_count ?? 0} serviceable zone(s)`,
      latency: latest?.degraded_fallback ? "Fallback" : "Nominal",
    },
  ];

  return (
    <div className="grid grid-cols-3 gap-[18px] max-tablet:grid-cols-1">
      {modules.map((mod) => (
        <section className={dataCardClass} key={mod.code}>
          <span className="float-right grid h-[38px] w-[38px] place-items-center rounded-[9px] bg-rose font-extrabold text-burgundy">
            {mod.code}
          </span>
          <span className={eyebrowClass()}>Config {data?.config_version ?? "v1.4"}</span>
          <h2 className="mb-[7px] text-[23px]">{mod.title}</h2>
          <div className="my-5 font-serif text-[35px] text-burgundy">{mod.value}</div>
          <p className="mb-3 text-[10px] text-muted">{mod.note}</p>
          <div className="flex justify-between border-t border-line py-3 text-[9px]">
            <span>Latest status / latency</span>
            <strong>{mod.latency}</strong>
          </div>
          <div className="flex justify-between border-t border-line py-3 text-[9px]">
            <span>Budget violations</span>
            <strong className="text-forest">0</strong>
          </div>
          {mod.code === "M2" && m2Flag ? (
            <button
              className={buttonClass({
                variant: "secondary",
                full: true,
                size: "xs",
                className: "mt-3",
              })}
              onClick={() => void toggleFlag(m2Flag.key, !m2Flag.enabled)}
            >
              {m2Flag.enabled ? "Disable M2 recommender" : "Enable M2 recommender"}
            </button>
          ) : (
            <button
              className={buttonClass({
                variant: "secondary",
                full: true,
                size: "xs",
                className: "mt-3",
              })}
              onClick={() => void loadIntel()}
            >
              Refresh telemetry
            </button>
          )}
        </section>
      ))}
    </div>
  );
}
