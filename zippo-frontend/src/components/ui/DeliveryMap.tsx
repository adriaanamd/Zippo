export type GeoMapPin = {
  label: string;
  title?: string;
  lat: number;
  lng: number;
  tone?: "burgundy" | "forest" | "ochre";
};

export type GeoMapZone = {
  name: string;
  polygon: Array<[number, number]>;
  active?: boolean;
};

type DeliveryMapProps = {
  variant?: "buyer" | "admin" | "dispatch";
  pins: GeoMapPin[];
  zones?: GeoMapZone[];
  badge?: string;
  children?: React.ReactNode;
};

const VARIANT_CLASSES = {
  buyer: "min-h-[290px]",
  admin: "min-h-[270px] rounded-[9px]",
  dispatch: "min-h-[570px] rounded-[9px] max-tablet:min-h-[400px] max-mobile:min-h-[320px]",
} as const;

const PIN_TONE_CLASSES = {
  burgundy: "bg-burgundy",
  forest: "bg-forest",
  ochre: "bg-ochre",
} as const;

const DEFAULT_BOUNDS = {
  minLat: 14.818,
  maxLat: 14.868,
  minLng: 120.248,
  maxLng: 120.302,
};

function computeBounds(pins: GeoMapPin[], zones?: GeoMapZone[]) {
  const lats: number[] = [];
  const lngs: number[] = [];
  for (const p of pins) {
    if (Number.isFinite(p.lat) && Number.isFinite(p.lng)) {
      lats.push(p.lat);
      lngs.push(p.lng);
    }
  }
  for (const z of zones ?? []) {
    for (const [lat, lng] of z.polygon) {
      if (Number.isFinite(lat) && Number.isFinite(lng)) {
        lats.push(lat);
        lngs.push(lng);
      }
    }
  }
  if (lats.length === 0) return DEFAULT_BOUNDS;
  const minLat = Math.min(...lats, DEFAULT_BOUNDS.minLat);
  const maxLat = Math.max(...lats, DEFAULT_BOUNDS.maxLat);
  const minLng = Math.min(...lngs, DEFAULT_BOUNDS.minLng);
  const maxLng = Math.max(...lngs, DEFAULT_BOUNDS.maxLng);
  return {
    minLat: minLat - 0.004,
    maxLat: maxLat + 0.004,
    minLng: minLng - 0.004,
    maxLng: maxLng + 0.004,
  };
}

function projectPoint(
  lat: number,
  lng: number,
  bounds: ReturnType<typeof computeBounds>,
): { xPct: number; yPct: number } {
  const lngSpan = Math.max(0.001, bounds.maxLng - bounds.minLng);
  const latSpan = Math.max(0.001, bounds.maxLat - bounds.minLat);
  const xPct = Math.min(92, Math.max(8, ((lng - bounds.minLng) / lngSpan) * 84 + 8));
  const yPct = Math.min(88, Math.max(10, (1 - (lat - bounds.minLat) / latSpan) * 78 + 10));
  return { xPct, yPct };
}

/** Coordinate-projected Olongapo map plotting real vendor, rider, drop-off, and service-zone geometry. */
export function DeliveryMap({
  variant = "buyer",
  pins,
  zones,
  badge,
  children,
}: DeliveryMapProps) {
  const bounds = computeBounds(pins, zones);

  return (
    <div
      className={`relative overflow-hidden border border-line bg-[#efeae4] ${VARIANT_CLASSES[variant]}`}
    >
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          backgroundImage:
            "linear-gradient(to right, #d9d1c9 1px, transparent 1px), linear-gradient(to bottom, #d9d1c9 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />
      {zones && zones.length > 0 && (
        <svg
          className="pointer-events-none absolute inset-0 h-full w-full"
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
        >
          {zones.map((zone) => {
            const pts = zone.polygon
              .map(([lat, lng]) => {
                const { xPct, yPct } = projectPoint(lat, lng, bounds);
                return `${xPct},${yPct}`;
              })
              .join(" ");
            return (
              <polygon
                key={zone.name}
                points={pts}
                fill={zone.active ? "rgba(137, 29, 44, 0.14)" : "rgba(137, 29, 44, 0.05)"}
                stroke="rgba(137, 29, 44, 0.55)"
                strokeDasharray="2 1.5"
                strokeWidth={zone.active ? "0.9" : "0.5"}
              />
            );
          })}
        </svg>
      )}
      {pins.map((pin, index) => {
        const { xPct, yPct } = projectPoint(pin.lat, pin.lng, bounds);
        const toneClass = PIN_TONE_CLASSES[pin.tone ?? "burgundy"];
        return (
          <span
            key={`${pin.label}-${index}-${pin.lat}-${pin.lng}`}
            title={
              pin.title ?? `${pin.label} (${pin.lat.toFixed(4)}, ${pin.lng.toFixed(4)})`
            }
            style={{ left: `${xPct}%`, top: `${yPct}%`, transform: "translate(-50%, -100%) rotate(-45deg)" }}
            className={`absolute z-[2] grid h-[30px] w-[30px] place-items-center rounded-[50%_50%_50%_4px] border-[3px] border-white text-[8px] font-extrabold text-white shadow-[0_3px_8px_rgba(60,40,40,0.28)] ${toneClass}`}
          >
            <span className="rotate-45">{pin.label}</span>
          </span>
        );
      })}
      {badge && (
        <div className="absolute bottom-2.5 right-2.5 z-[4] rounded-[7px] border border-line bg-white/95 px-[9px] py-[6px] text-[8px] font-medium text-muted">
          {badge}
        </div>
      )}
      {children}
    </div>
  );
}
