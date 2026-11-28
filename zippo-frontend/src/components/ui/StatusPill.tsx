type StatusPillProps = {
  children: React.ReactNode;
  urgent?: boolean;
};

/** Renders a status badge pill with standard or urgent styling. */
export function StatusPill({ children, urgent = false }: StatusPillProps) {
  return (
    <span
      className={`inline-flex w-max rounded-full px-[9px] py-1.5 text-[8px] font-extrabold ${
        urgent ? "bg-[#fff2dc] text-[#8b5808]" : "bg-[#f7e8e9] text-burgundy"
      }`}
    >
      {children}
    </span>
  );
}
