export function Brand({ light = false, compact = false }: { light?: boolean; compact?: boolean }) {
  return (
    <div className={`brand ${light ? 'brand-light' : ''}`}>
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
  )
}

export function ArrowIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" /></svg>
  )
}

export function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6" /></svg>
  )
}
