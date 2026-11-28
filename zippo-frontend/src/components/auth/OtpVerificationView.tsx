"use client";

import { useState } from "react";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/providers/AuthProvider";
import { buttonClass, eyebrowClass, plainLinkClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

type OtpVerificationViewProps = {
  phone?: string;
  onBack: () => void;
  onVerify: () => void;
};

export function OtpVerificationView({ phone, onBack, onVerify }: OtpVerificationViewProps) {
  const { verifyPhoneOtp, requestPhoneOtp } = useAuth();
  const [digits, setDigits] = useState<string[]>(["", "", "", "", "", ""]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleDigit = (idx: number, val: string) => {
    const clean = val.replace(/\D/g, "").slice(-1);
    const next = [...digits];
    next[idx] = clean;
    setDigits(next);
  };

  const handleSubmit = async () => {
    const code = digits.join("");
    if (code.length !== 6) {
      setError("Enter all 6 digits");
      return;
    }
    setLoading(true);
    setError("");
    try {
      await verifyPhoneOtp(code);
      onVerify();
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "OTP verification failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="relative grid min-h-screen items-center overflow-y-auto px-[clamp(30px,7vw,110px)] pb-[55px] pt-8 max-mobile:items-start max-mobile:px-5 max-mobile:pb-[35px] max-mobile:pt-[75px]">
      <button
        className="absolute left-[34px] top-7 border-0 bg-transparent text-[10px] font-semibold text-muted max-mobile:left-[17px] max-mobile:top-[22px]"
        onClick={onBack}
      >
        ← Back
      </button>
      <div className="mx-auto mt-[55px] w-full max-w-[500px] max-mobile:mt-0">
        <span className="mb-[25px] grid h-[58px] w-[58px] place-items-center rounded-full bg-rose text-burgundy [&_svg]:h-[25px] [&_svg]:w-[25px]">
          <CheckIcon />
        </span>
        <span className={eyebrowClass()}>Phone verification</span>
        <h1 className="mb-2.5 font-serif text-[42px] font-normal leading-[1.06] tracking-[-0.025em] max-mobile:text-[36px]">
          Check your mobile
        </h1>
        <p className="text-[11px] leading-[1.6] text-muted">
          Enter the six-digit OTP sent to {phone || "your mobile"} before placing your first COD
          order.
        </p>
        <div className="mb-[22px] mt-[30px] grid grid-cols-6 gap-2 max-mobile:gap-[5px]">
          {digits.map((digit, i) => (
            <input
              className="h-[53px] w-full min-w-0 rounded-[9px] border border-line text-center text-[19px] font-bold max-mobile:h-12"
              key={i}
              inputMode="numeric"
              maxLength={1}
              value={digit}
              onChange={(e) => handleDigit(i, e.target.value)}
              aria-label={`Digit ${i + 1}`}
            />
          ))}
        </div>
        {error && (
          <div className="mb-3 rounded-[8px] border border-[#ebc2c6] bg-rose p-2.5 text-[9px] text-burgundy">
            {error}
          </div>
        )}
        <button className={buttonClass({ full: true })} disabled={loading} onClick={handleSubmit}>
          {loading ? "Verifying…" : "Verify and continue"}
        </button>
        {phone && (
          <button
            className={`${plainLinkClass} mx-auto mt-[15px] block`}
            type="button"
            onClick={() => void requestPhoneOtp(phone)}
          >
            Resend code
          </button>
        )}
      </div>
    </section>
  );
}
