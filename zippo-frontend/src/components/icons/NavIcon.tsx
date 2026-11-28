const NAV_ICON_PATHS = [
  <>
    <rect x="3" y="3" width="7" height="7" />
    <rect x="14" y="3" width="7" height="7" />
    <rect x="3" y="14" width="7" height="7" />
    <rect x="14" y="14" width="7" height="7" />
  </>,
  <>
    <path d="M4 6h16M4 12h16M4 18h10" />
    <circle cx="19" cy="18" r="2" />
  </>,
  <>
    <path d="M6 3h12v18H6zM9 7h6M9 11h6M9 15h4" />
  </>,
  <>
    <path d="M3 10 12 3l9 7v10H3zM8 20v-7h8v7" />
  </>,
  <>
    <circle cx="12" cy="8" r="4" />
    <path d="M4 21c1-5 4-7 8-7s7 2 8 7" />
  </>,
  <>
    <path d="M4 7h16v12H4zM7 4h10v3M7 11h10M7 15h6" />
  </>,
  <>
    <path d="M4 19V9M10 19V4M16 19v-7M22 19H2" />
  </>,
  <>
    <circle cx="12" cy="12" r="3" />
    <path d="M19 12a7 7 0 0 0-.1-1l2-1-2-4-2 1a7 7 0 0 0-2-1l-.3-2h-5l-.3 2a7 7 0 0 0-2 1l-2-1-2 4 2 1a7 7 0 0 0 0 2l-2 1 2 4 2-1a7 7 0 0 0 2 1l.3 2h5l.3-2a7 7 0 0 0 2-1l2 1 2-4-2-1c.1-.3.1-.7.1-1Z" />
  </>,
  <>
    <path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5" />
  </>,
];

export function NavIcon({ index }: { index: number }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      {NAV_ICON_PATHS[index % NAV_ICON_PATHS.length]}
    </svg>
  );
}
