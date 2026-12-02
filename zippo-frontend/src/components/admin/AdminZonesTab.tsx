"use client";

import { useEffect, useState } from "react";
import { ApiClientError, apiFetch } from "@/lib/api/client";
import { peso } from "@/lib/format/currency";
import { useNotice } from "@/providers/NoticeProvider";
import type { AdminZoneDTO } from "@/components/admin/AdminPortal";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { DeliveryMap } from "@/components/ui/DeliveryMap";
import { StatusPill } from "@/components/ui/StatusPill";

const DEFAULT_POLYGON = [
  [14.825, 120.275],
  [14.845, 120.275],
  [14.845, 120.295],
  [14.825, 120.295],
];

function parsePolygonCoordinates(raw: string): Array<[number, number]> {
  const parsed: unknown = JSON.parse(raw);
  if (
    !Array.isArray(parsed) ||
    parsed.length < 3 ||
    !parsed.every(
      (point) =>
        Array.isArray(point) &&
        point.length === 2 &&
        point.every((coordinate) => typeof coordinate === "number" && Number.isFinite(coordinate)),
    )
  ) {
    throw new Error("Enter a polygon as at least three [latitude, longitude] pairs.");
  }
  return parsed as Array<[number, number]>;
}

export function AdminZonesTab({
  zones,
  onRefresh,
}: {
  zones: AdminZoneDTO[];
  onRefresh: () => Promise<void>;
}) {
  const { showNotice } = useNotice();
  const [selectedId, setSelectedId] = useState<string>(zones[0]?.id ?? "");
  const [newName, setNewName] = useState("");
  const [newFeePhp, setNewFeePhp] = useState(70);
  const [newPolygon, setNewPolygon] = useState(JSON.stringify(DEFAULT_POLYGON, null, 2));
  const [creating, setCreating] = useState(false);
  const [editName, setEditName] = useState(zones[0]?.name ?? "");
  const [editFeePhp, setEditFeePhp] = useState(
    Math.round((zones[0]?.base_fee_centavos ?? 0) / 100),
  );
  const [editPolygon, setEditPolygon] = useState(
    JSON.stringify(zones[0]?.polygon ?? DEFAULT_POLYGON, null, 2),
  );
  const [saving, setSaving] = useState(false);

  const selectedZone = zones.find((z) => z.id === selectedId) ?? zones[0] ?? null;

  useEffect(() => {
    if (!selectedZone) return;
    setEditName(selectedZone.name);
    setEditFeePhp(Math.round(selectedZone.base_fee_centavos / 100));
    setEditPolygon(JSON.stringify(selectedZone.polygon, null, 2));
  }, [selectedZone]);

  const zonePins = zones.map((z) => {
    const pts = z.polygon;
    const avgLat = pts.length ? pts.reduce((s, p) => s + p[0], 0) / pts.length : 14.835;
    const avgLng = pts.length ? pts.reduce((s, p) => s + p[1], 0) / pts.length : 120.283;
    return {
      label: z.name.slice(0, 2).toUpperCase(),
      title: `${z.name} (${peso(Math.round(z.base_fee_centavos / 100))})`,
      lat: avgLat,
      lng: avgLng,
      tone: (selectedZone?.id === z.id ? "burgundy" : "ochre") as "burgundy" | "ochre",
    };
  });

  const handleCreateZone = async () => {
    if (!newName.trim()) return;
    setCreating(true);
    try {
      const polygon = parsePolygonCoordinates(newPolygon);
      await apiFetch("/v1/admin/zones", {
        method: "POST",
        body: JSON.stringify({
          name: newName.trim(),
          base_fee_centavos: Math.round(newFeePhp * 100),
          polygon,
        }),
      });
      setNewName("");
      showNotice("Service zone created.");
      await onRefresh();
    } catch (err) {
      showNotice(
        err instanceof Error && !(err instanceof ApiClientError)
          ? err.message
          : err instanceof ApiClientError
            ? err.message
            : "Failed to create zone.",
      );
    } finally {
      setCreating(false);
    }
  };

  const handleSaveZone = async () => {
    if (!selectedZone || !editName.trim()) return;
    setSaving(true);
    try {
      const polygon = parsePolygonCoordinates(editPolygon);
      await apiFetch(`/v1/admin/zones/${selectedZone.id}`, {
        method: "PUT",
        body: JSON.stringify({
          name: editName.trim(),
          base_fee_centavos: Math.round(editFeePhp * 100),
          polygon,
        }),
      });
      showNotice("Service zone updated.");
      await onRefresh();
    } catch (err) {
      showNotice(
        err instanceof Error && !(err instanceof ApiClientError)
          ? err.message
          : err instanceof ApiClientError
            ? err.message
            : "Failed to update zone.",
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid grid-cols-[1.55fr_0.75fr] gap-[18px] max-tablet:grid-cols-1">
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Serviceable polygons</span>
            <h2 className="m-0 text-[23px]">{selectedZone?.name ?? "No zones"}</h2>
          </div>
          <StatusPill>
            {selectedZone
              ? `${peso(Math.round(selectedZone.base_fee_centavos / 100))} base fee`
              : "Unconfigured"}
          </StatusPill>
        </div>
        <DeliveryMap
          variant="dispatch"
          zones={zones.map((z) => ({
            name: z.name,
            polygon: z.polygon,
            active: selectedZone?.id === z.id,
          }))}
          pins={zonePins}
          badge="Olongapo polygon coverage"
        />
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Zone controls</span>
        <h2 className="mb-[7px] text-[23px]">Fee bands</h2>
        {zones.map((item) => {
          const active = selectedZone?.id === item.id;
          return (
            <button
              className={`mb-2 flex w-full items-center justify-between rounded-[8px] border p-3 text-left ${
                active ? "border-burgundy bg-rose" : "border-line bg-white"
              }`}
              onClick={() => setSelectedId(item.id)}
              key={item.id}
            >
              <span className="flex flex-col text-[9px]">
                <strong>{item.name}</strong>
                <small className="mt-[3px] text-[7px] text-muted">
                  {peso(Math.round(item.base_fee_centavos / 100))} base fee
                </small>
              </span>
              <b className="text-[7px] text-burgundy">{active ? "Selected" : "View"}</b>
            </button>
          );
        })}
        {selectedZone && (
          <>
            <hr className="my-4 border-0 border-t border-line" />
            <span className={eyebrowClass()}>Selected zone</span>
            <label className={fieldLabelClass}>
              Zone name
              <input
                className={fieldInputClass}
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
              />
            </label>
            <label className={fieldLabelClass}>
              Base fee (PHP)
              <input
                className={fieldInputClass}
                type="number"
                min={0}
                value={editFeePhp}
                onChange={(e) => setEditFeePhp(Number(e.target.value))}
              />
            </label>
            <label className={fieldLabelClass}>
              Polygon coordinates (latitude, longitude)
              <textarea
                className={`${fieldInputClass} min-h-[120px] font-mono text-[8px]`}
                value={editPolygon}
                onChange={(e) => setEditPolygon(e.target.value)}
                spellCheck={false}
              />
            </label>
            <button
              className={buttonClass({ full: true })}
              disabled={saving || !editName.trim()}
              onClick={() => void handleSaveZone()}
            >
              {saving ? "Saving…" : "Save zone changes"}
            </button>
          </>
        )}
        <hr className="my-4 border-0 border-t border-line" />
        <label className={fieldLabelClass}>
          New zone name
          <input
            className={fieldInputClass}
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="e.g. Subic Bay Freeport"
          />
        </label>
        <label className={fieldLabelClass}>
          Base fee (PHP)
          <input
            className={fieldInputClass}
            type="number"
            value={newFeePhp}
            onChange={(e) => setNewFeePhp(Number(e.target.value))}
          />
        </label>
        <label className={fieldLabelClass}>
          Polygon coordinates (latitude, longitude)
          <textarea
            className={`${fieldInputClass} min-h-[120px] font-mono text-[8px]`}
            value={newPolygon}
            onChange={(e) => setNewPolygon(e.target.value)}
            spellCheck={false}
          />
        </label>
        <button
          className={buttonClass({ full: true, className: "mt-3" })}
          disabled={creating || !newName.trim()}
          onClick={() => void handleCreateZone()}
        >
          {creating ? "Creating…" : "Add service zone"}
        </button>
      </aside>
    </div>
  );
}
