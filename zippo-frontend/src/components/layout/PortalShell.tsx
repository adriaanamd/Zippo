"use client";

import { NavIcon } from "@/components/icons/NavIcon";

type PortalShellProps = {
  portal: string;
  nav: string[];
  children: React.ReactNode;
  mobile?: boolean;
  active?: string;
  onNav?: (item: string) => void;
};

export function PortalShell({ portal, nav, children, mobile, active, onNav }: PortalShellProps) {
  return (
    <div className={`portal-shell ${mobile ? "mobile-portal" : ""}`}>
      <aside className="portal-side">
        <div className="side-title">
          <span>{portal}</span>
          <small>Workspace</small>
        </div>
        <nav>
          {nav.map((item, i) => (
            <button
              className={(active ? active === item : i === 0) ? "active" : ""}
              onClick={() => onNav?.(item)}
              key={item}
            >
              <i>
                <NavIcon index={i} />
              </i>
              <span>{item}</span>
            </button>
          ))}
        </nav>
        <div className="demo-note">
          <strong>Demo workspace</strong>
          <span>Simulated data · No live activity</span>
        </div>
      </aside>
      <div className="portal-main">{children}</div>
    </div>
  );
}
