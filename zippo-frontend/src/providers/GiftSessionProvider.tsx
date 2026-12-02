"use client";

import { createContext, useCallback, useContext, useState } from "react";
import type { Gift } from "@/types/gift";
import {
  apiFetch,
  mapRecommendedGift,
  type BackendOrder,
  type GiftRequestResponse,
} from "@/lib/api/client";

export type ActiveGiftRequestSummary = {
  occasion: string;
  relationship: string;
  budget: number;
  area: string;
  slot: string;
  address?: string;
  windowStartIso: string;
  windowEndIso: string;
  runId?: string;
  giftRequestId?: string;
  formStartedAt?: string;
  relaxedCriteria?: string[];
};

type GiftSessionContextValue = {
  activeRequest: ActiveGiftRequestSummary;
  topPicks: Gift[];
  lastOrder: BackendOrder | null;
  giftNote: string;
  hideSenderName: boolean;
  setGiftNote: (note: string) => void;
  setHideSenderName: (hide: boolean) => void;
  submitGiftRequest: (input: {
    occasion: string;
    relationship: string;
    budget: number;
    area: string;
    slot: string;
    address?: string;
    formStartedAt?: string;
  }) => Promise<Gift[]>;
  setLastOrder: (order: BackendOrder | null) => void;
};

function computeWindowForSlot(slot: string): { startIso: string; endIso: string } {
  const now = new Date();
  const base = new Date(now.getTime() + 3 * 60 * 60 * 1000);
  if (slot.includes("11:00")) {
    base.setTime(now.getTime() + 2 * 60 * 60 * 1000);
  } else if (slot.includes("4:30")) {
    base.setTime(now.getTime() + 5 * 60 * 60 * 1000);
  }
  const end = new Date(base.getTime() + 60 * 60 * 1000);
  return { startIso: base.toISOString(), endIso: end.toISOString() };
}

const DEFAULT_WINDOW = computeWindowForSlot("2:00–3:00 PM");

const GiftSessionContext = createContext<GiftSessionContextValue | null>(null);

export function GiftSessionProvider({ children }: { children: React.ReactNode }) {
  const [activeRequest, setActiveRequest] = useState<ActiveGiftRequestSummary>({
    occasion: "Birthday",
    relationship: "Close friend",
    budget: 700,
    area: "East Bajac-Bajac",
    slot: "2:00–3:00 PM",
    windowStartIso: DEFAULT_WINDOW.startIso,
    windowEndIso: DEFAULT_WINDOW.endIso,
  });
  const [topPicks, setTopPicks] = useState<Gift[]>([]);
  const [lastOrder, setLastOrder] = useState<BackendOrder | null>(null);
  const [giftNote, setGiftNote] = useState("");
  const [hideSenderName, setHideSenderName] = useState(false);

  const submitGiftRequest = useCallback(
    async (input: {
      occasion: string;
      relationship: string;
      budget: number;
      area: string;
      slot: string;
      address?: string;
      formStartedAt?: string;
    }) => {
      const { startIso, endIso } = computeWindowForSlot(input.slot);
      const formStartedAt = input.formStartedAt ?? new Date().toISOString();
      const data = await apiFetch<GiftRequestResponse>("/v1/gift-requests", {
        method: "POST",
        body: JSON.stringify({
          occasion: input.occasion,
          relationship: input.relationship,
          age_band: "18-24",
          budget_max_centavos: Math.round(input.budget * 100),
          delivery_area: input.area,
          window_start: startIso,
          window_end: endIso,
          form_started_at: formStartedAt,
        }),
      });
      const mapped = data.top_picks.map(mapRecommendedGift);
      setTopPicks(mapped);
      setActiveRequest({
        ...input,
        windowStartIso: startIso,
        windowEndIso: endIso,
        runId: data.run_id,
        giftRequestId: data.gift_request_id,
        formStartedAt,
        relaxedCriteria: data.relaxed_criteria,
      });
      return mapped;
    },
    [],
  );

  return (
    <GiftSessionContext.Provider
      value={{
        activeRequest,
        topPicks,
        lastOrder,
        giftNote,
        hideSenderName,
        setGiftNote,
        setHideSenderName,
        submitGiftRequest,
        setLastOrder,
      }}
    >
      {children}
    </GiftSessionContext.Provider>
  );
}

export function useGiftSession(): GiftSessionContextValue {
  const ctx = useContext(GiftSessionContext);
  if (!ctx) throw new Error("useGiftSession must be used within GiftSessionProvider");
  return ctx;
}
