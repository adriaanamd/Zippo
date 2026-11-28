import { CheckIcon } from "@/components/icons/CheckIcon";
import { Brand } from "@/components/ui/Brand";

export function AuthAside() {
  return (
    <aside className="auth-aside">
      <div className="auth-aside-overlay" />
      <div className="auth-brand">
        <Brand light />
      </div>
      <div className="auth-quote">
        <span className="eyebrow light">Made for meaningful moments</span>
        <h2>A thoughtful gift is closer than you think.</h2>
        <p>Discover local gifts, stay within budget, and schedule every surprise with clarity.</p>
        <div className="auth-proof">
          <span>
            <CheckIcon /> Cash on delivery
          </span>
          <span>
            <CheckIcon /> Budget-safe picks
          </span>
          <span>
            <CheckIcon /> Local-first catalog
          </span>
        </div>
      </div>
      <small>Olongapo City · Frontend demonstration</small>
    </aside>
  );
}
