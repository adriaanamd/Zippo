export function HeartIcon({ filled = false }: { filled?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className={filled ? "fill-current" : ""}>
      <path d="M12 20.5s-7.5-4.8-9.3-9.2C1.4 8.2 3.1 4.5 6.8 4.5c2 0 3.6 1 5.2 2.9 1.6-1.9 3.2-2.9 5.2-2.9 3.7 0 5.4 3.7 4.1 6.8-1.8 4.4-9.3 9.2-9.3 9.2Z" />
    </svg>
  );
}
