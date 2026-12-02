"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { AuthMode } from "@/types/auth";
import type { Role } from "@/types/role";
import { ApiClientError } from "@/lib/api/client";
import { useAuth } from "@/providers/AuthProvider";
import {
  buttonClass,
  checkRowClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { Brand } from "@/components/ui/Brand";
import { AuthAside } from "@/components/auth/AuthAside";
import { OtpVerificationView } from "@/components/auth/OtpVerificationView";
import { DemoAccountSelector } from "@/components/auth/DemoAccountSelector";

export function AuthFormPanel() {
  const router = useRouter();
  const { signIn, registerBuyer, registerVendor, registerRider, demoLogin, requestPhoneOtp } =
    useAuth();
  const [mode, setMode] = useState<AuthMode>("signin");
  const [accountType, setAccountType] = useState<"buyer" | "vendor" | "rider">("buyer");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      if (mode === "forgot") {
        setMessage("Password reset instructions prepared. Contact ops if urgent.");
      } else if (mode === "register") {
        if (accountType === "vendor") {
          await registerVendor(fullName, email, password);
        } else if (accountType === "rider") {
          await registerRider(fullName, email, password);
        } else {
          await registerBuyer(fullName, email, password);
        }
        if (phone.trim()) {
          await requestPhoneOtp(phone.trim());
        }
        setMode("verify");
      } else {
        const loggedUser = await signIn(email, password);
        if (
          loggedUser.roles.includes("vendor_owner") ||
          loggedUser.roles.includes("vendor_staff")
        ) {
          router.push("/vendor/dashboard");
        } else if (loggedUser.roles.includes("rider")) {
          router.push("/rider/dashboard");
        } else {
          router.push("/app/recommendations");
        }
      }
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Unable to reach ZIPPO API");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoSelect = async (href: string, role?: Role) => {
    setLoading(true);
    setError("");
    try {
      if (role) {
        await demoLogin(role);
      }
      router.push(href);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Unable to reach ZIPPO API");
    } finally {
      setLoading(false);
    }
  };

  const authPageClass =
    "grid min-h-screen grid-cols-[minmax(360px,0.9fr)_minmax(520px,1.1fr)] bg-white max-tablet:grid-cols-[320px_1fr] max-mobile:block";

  if (mode === "verify") {
    return (
      <div className={authPageClass}>
        <AuthAside />
        <OtpVerificationView
          phone={phone}
          onBack={() => setMode("register")}
          onVerify={() =>
            router.push(
              accountType === "vendor"
                ? "/vendor/dashboard"
                : accountType === "rider"
                  ? "/rider/dashboard"
                  : "/app/recommendations",
            )
          }
        />
      </div>
    );
  }

  return (
    <div className={authPageClass}>
      <AuthAside />
      <section className="relative grid min-h-screen items-center overflow-y-auto px-[clamp(30px,7vw,110px)] pb-[55px] pt-8 max-mobile:items-start max-mobile:px-5 max-mobile:pb-[35px] max-mobile:pt-[75px]">
        <button
          className="absolute left-[34px] top-7 border-0 bg-transparent text-[10px] font-semibold text-muted max-mobile:left-[17px] max-mobile:top-[22px]"
          onClick={() => router.push("/")}
        >
          ← Back to ZIPPO
        </button>
        <div className="mx-auto mt-[55px] w-full max-w-[500px] max-mobile:mt-0">
          <Brand className="mb-[45px] hidden max-mobile:flex" />
          <div className="mb-[25px] mt-7">
            <span className={eyebrowClass()}>
              {mode === "register"
                ? "Create your account"
                : mode === "forgot"
                  ? "Account recovery"
                  : "Welcome back"}
            </span>
            <h1 className="mb-2.5 font-serif text-[42px] font-normal leading-[1.06] tracking-[-0.025em] max-mobile:text-[36px]">
              {mode === "register"
                ? "Start sending thoughtful gifts."
                : mode === "forgot"
                  ? "Reset your password."
                  : "Sign in to ZIPPO."}
            </h1>
            <p className="text-[11px] leading-[1.6] text-muted">
              {mode === "register"
                ? "Create a buyer, local vendor, or rider applicant account."
                : mode === "forgot"
                  ? "Enter your email to prepare a reset request."
                  : "Continue to your orders, shop, or operations workspace."}
            </p>
          </div>
          <form onSubmit={handleSubmit}>
            {mode === "register" && (
              <div className="mb-3 grid grid-cols-3 gap-2 rounded-[10px] border border-line bg-warm p-1.5">
                <button
                  type="button"
                  onClick={() => setAccountType("buyer")}
                  className={`rounded-[7px] py-2 text-[10px] font-bold ${
                    accountType === "buyer" ? "bg-white text-burgundy shadow-sm" : "text-muted"
                  }`}
                >
                  Gift buyer
                </button>
                <button
                  type="button"
                  onClick={() => setAccountType("vendor")}
                  className={`rounded-[7px] py-2 text-[10px] font-bold ${
                    accountType === "vendor" ? "bg-white text-burgundy shadow-sm" : "text-muted"
                  }`}
                >
                  Vendor shop
                </button>
                <button
                  type="button"
                  onClick={() => setAccountType("rider")}
                  className={`rounded-[7px] py-2 text-[10px] font-bold ${
                    accountType === "rider" ? "bg-white text-burgundy shadow-sm" : "text-muted"
                  }`}
                >
                  Rider applicant
                </button>
              </div>
            )}
            {mode === "register" && (
              <label className={fieldLabelClass}>
                Full name
                <input
                  className={fieldInputClass}
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your name"
                />
              </label>
            )}
            <label className={fieldLabelClass}>
              Email address
              <input
                className={fieldInputClass}
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </label>
            {mode !== "forgot" && (
              <label className={fieldLabelClass}>
                Password
                <div className="relative">
                  <input
                    className={`${fieldInputClass} w-full pr-[60px]`}
                    required
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={
                      mode === "register" ? "At least 8 characters" : "Enter your password"
                    }
                  />
                  <button
                    className="absolute right-3 top-1/2 -translate-y-1/2 border-0 bg-transparent text-[9px] font-bold text-burgundy"
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
              </label>
            )}
            {mode === "register" && (
              <label className={fieldLabelClass}>
                Mobile number
                <input
                  className={fieldInputClass}
                  required
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+639171234567"
                />
              </label>
            )}
            {mode === "signin" && (
              <div className="mt-[15px] flex items-center justify-between">
                <label className="flex items-center gap-[7px] text-[9px] text-muted">
                  <input className="accent-burgundy" type="checkbox" /> Remember me
                </label>
                <button
                  className="border-0 bg-transparent text-[9px] font-bold text-burgundy"
                  type="button"
                  onClick={() => {
                    setMode("forgot");
                    setMessage("");
                  }}
                >
                  Forgot password?
                </button>
              </div>
            )}
            {mode === "register" && (
              <label className={checkRowClass}>
                <input required type="checkbox" /> I agree to the Terms and Privacy Notice.
              </label>
            )}
            {message && (
              <div className="mt-3.5 flex items-center gap-[7px] rounded-[8px] bg-[#edf8f1] p-[11px] text-[9px] text-forest [&_svg]:w-[13px]">
                <CheckIcon />
                {message}
              </div>
            )}
            {error && (
              <div className="mt-3.5 rounded-[8px] border border-[#ebc2c6] bg-rose p-[11px] text-[9px] text-burgundy">
                {error}
              </div>
            )}
            <button
              className={buttonClass({ full: true, className: "mt-[22px]" })}
              disabled={loading}
            >
              {loading
                ? "Please wait…"
                : mode === "register"
                  ? "Create account"
                  : mode === "forgot"
                    ? "Prepare reset link"
                    : "Sign in"}
            </button>
          </form>
          {mode !== "forgot" && <DemoAccountSelector onSelect={handleDemoSelect} />}
          <div className="mt-[22px] text-center text-[10px] text-muted [&_button]:border-0 [&_button]:bg-transparent [&_button]:px-[3px] [&_button]:py-0 [&_button]:font-bold [&_button]:text-burgundy">
            {mode === "signin" ? (
              <>
                New to ZIPPO? <button onClick={() => setMode("register")}>Create an account</button>
              </>
            ) : mode === "register" ? (
              <>
                Already have an account? <button onClick={() => setMode("signin")}>Sign in</button>
              </>
            ) : (
              <button onClick={() => setMode("signin")}>Return to sign in</button>
            )}
          </div>
          <p className="mx-auto mt-3.5 max-w-[390px] text-center text-[8px] leading-[1.6] text-muted">
            Connected to FastAPI via server-side API-key proxy (`/api/zippo`).
          </p>
        </div>
      </section>
    </div>
  );
}
