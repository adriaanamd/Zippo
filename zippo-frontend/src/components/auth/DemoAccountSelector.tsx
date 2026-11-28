import { DEMO_ACCOUNTS } from "@/lib/auth/demoAccounts";
import { ArrowIcon } from "@/components/icons/ArrowIcon";

export function DemoAccountSelector({ onSelect }: { onSelect: (href: string) => void }) {
  return (
    <>
      <div className="auth-divider">
        <span>or use a demo account</span>
      </div>
      <div className="demo-accounts">
        {DEMO_ACCOUNTS.map((account) => (
          <button onClick={() => onSelect(account.href)} key={account.role}>
            <span>{account.initials}</span>
            <div>
              <strong>{account.title}</strong>
              <small>{account.copy}</small>
            </div>
            <ArrowIcon />
          </button>
        ))}
      </div>
    </>
  );
}
