"use client";

import { CheckIcon } from "@/components/icons/CheckIcon";

type OtpVerificationViewProps = {
  onBack: () => void;
  onVerify: () => void;
};

export function OtpVerificationView({ onBack, onVerify }: OtpVerificationViewProps) {
  return (
    <section className="auth-panel">
      <button className="auth-back" onClick={onBack}>
        ← Back
      </button>
      <div className="auth-form-wrap">
        <span className="auth-icon">
          <CheckIcon />
        </span>
        <span className="eyebrow">Phone verification</span>
        <h1>Check your mobile</h1>
        <p>
          Enter the six-digit demo code sent to your phone. Verification is simulated in this
          frontend.
        </p>
        <div className="otp-row">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <input key={i} inputMode="numeric" maxLength={1} aria-label={`Digit ${i + 1}`} />
          ))}
        </div>
        <button className="button full" onClick={onVerify}>
          Verify and continue
        </button>
        <button className="plain-link auth-center">Resend demo code</button>
      </div>
    </section>
  );
}
