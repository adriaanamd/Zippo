type BrandProps = {
  light?: boolean;
  compact?: boolean;
};

export function Brand({ light = false, compact = false }: BrandProps) {
  return (
    <div className={`brand ${light ? "brand-light" : ""}`}>
      <div className="brand-mark" aria-hidden="true">
        <span className="wing wing-a" />
        <span className="wing wing-b" />
        <b>Z</b>
        <span className="parcel" />
      </div>
      {!compact && (
        <div className="brand-type">
          <strong>ZIPPO</strong>
          <small>Zip your pick. We make it quick.</small>
        </div>
      )}
    </div>
  );
}
