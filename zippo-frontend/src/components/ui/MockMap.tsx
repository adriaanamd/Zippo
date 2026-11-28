type MapPin = {
  label: string;
  className?: string;
  style?: React.CSSProperties;
};

type MockMapProps = {
  variant?: "buyer" | "admin" | "dispatch";
  showThirdRoad?: boolean;
  showZoneShape?: boolean;
  pins: MapPin[];
  badge?: string;
  children?: React.ReactNode;
};

const VARIANT_CLASSES = {
  buyer: "min-h-[290px]",
  admin: "min-h-[270px] rounded-[9px]",
  dispatch: "min-h-[570px] rounded-[9px] max-tablet:min-h-[400px] max-mobile:min-h-[320px]",
} as const;

const ROAD_BASE = "absolute -left-[10%] h-[18px] w-[120%] bg-white shadow-[0_0_0_1px_#ddd]";

/** Renders the illustrative Olongapo street-grid map used across tracking and dispatch views. */
export function MockMap({
  variant = "buyer",
  showThirdRoad = false,
  showZoneShape = false,
  pins,
  badge,
  children,
}: MockMapProps) {
  return (
    <div className={`relative overflow-hidden bg-[#eeeae5] ${VARIANT_CLASSES[variant]}`}>
      {showZoneShape && (
        <div className="absolute left-[18%] top-[14%] h-[68%] w-[60%] -rotate-[8deg] rounded-[45%_30%_50%_35%] border-[3px] border-dashed border-burgundy/50 bg-crimson/[0.08]" />
      )}
      <div className={`${ROAD_BASE} top-[45%] -rotate-[28deg]`} />
      <div className={`${ROAD_BASE} top-[31%] rotate-[37deg]`} />
      {showThirdRoad && <div className={`${ROAD_BASE} top-[72%] rotate-[2deg]`} />}
      {pins.map((pin, index) => (
        <span
          key={`${pin.label}-${index}`}
          style={pin.style}
          className={`absolute z-[2] grid h-[31px] w-[31px] -rotate-45 place-items-center rounded-[50%_50%_50%_4px] border-[3px] border-white bg-burgundy text-[8px] font-extrabold text-white shadow-[0_3px_8px_#999] ${
            pin.className ?? ""
          }`.trim()}
        >
          <span className="rotate-45">{pin.label}</span>
        </span>
      ))}
      {badge && (
        <div className="absolute bottom-2.5 right-2.5 z-[4] rounded-[7px] bg-white px-[9px] py-[7px] text-[7px]">
          {badge}
        </div>
      )}
      {children}
    </div>
  );
}
