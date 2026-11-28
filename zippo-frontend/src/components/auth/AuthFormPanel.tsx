"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { AuthMode } from "@/types/auth";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { Brand } from "@/components/ui/Brand";
import { AuthAside } from "@/components/auth/AuthAside";
import { OtpVerificationView } from "@/components/auth/OtpVerificationView";
import { DemoAccountSelector } from "@/components/auth/DemoAccountSelector";

export function AuthFormPanel() {
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      if (mode === "forgot") {
        setMessage("A simulated reset link has been prepared. No email was sent.");
      } else if (mode === "register") {
        setMode("verify");
      } else {
        router.push("/app/recommendations");
      }
    }, 650);
  };

  const handleDemoSelect = (href: string) => {
    setLoading(true);
    setTimeout(() => router.push(href), 350);
  };

  if (mode === "verify") {
    return (
      <div className="auth-page">
        <AuthAside />
        <OtpVerificationView
          onBack={() => setMode("register")}
          onVerify={() => router.push("/app/recommendations")}
        />
      </div>
    );
  }

  return (
    <div className="auth-page">
      <AuthAside />
      <section className="auth-panel">
        <button className="auth-back" onClick={() => router.push("/")}>
          ← Back to ZIPPO
        </button>
        <div className="auth-form-wrap">
          <Brand />
          <div className="auth-heading">
            <span className="eyebrow">
              {mode === "register"
                ? "Create your account"
                : mode === "forgot"
                  ? "Account recovery"
                  : "Welcome back"}
            </span>
            <h1>
              {mode === "register"
                ? "Start sending thoughtful gifts."
                : mode === "forgot"
                  ? "Reset your password."
                  : "Sign in to ZIPPO."}
            </h1>
            <p>
              {mode === "register"
                ? "Create a buyer account. Vendor and rider applications use their dedicated portals."
                : mode === "forgot"
                  ? "Enter your email to prepare a simulated reset link."
                  : "Continue to your orders, shop, or operations workspace."}
            </p>
          </div>
          <form onSubmit={handleSubmit}>
            {mode === "register" && (
              <label className="field-label">
                Full name
                <input required placeholder="Your name" />
              </label>
            )}
            <label className="field-label">
              Email address
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </label>
            {mode !== "forgot" && (
              <label className="field-label">
                Password
                <div className="password-field">
                  <input
                    required
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={
                      mode === "register" ? "At least 8 characters" : "Enter your password"
                    }
                  />
                  <button type="button" onClick={() => setShowPassword(!showPassword)}>
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
              </label>
            )}
            {mode === "register" && (
              <label className="field-label">
                Mobile number
                <input required type="tel" placeholder="+63 9XX XXX XXXX" />
              </label>
            )}
            {mode === "signin" && (
              <div className="auth-options">
                <label>
                  <input type="checkbox" /> Remember me
                </label>
                <button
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
              <label className="check-row">
                <input required type="checkbox" /> I agree to the Terms and Privacy Notice for this
                demo.
              </label>
            )}
            {message && (
              <div className="auth-message">
                <CheckIcon />
                {message}
              </div>
            )}
            <button className="button full auth-submit" disabled={loading}>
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
          <div className="auth-switch">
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
          <p className="auth-disclaimer">
            Frontend simulation only. Demo sign-in does not authenticate, send OTPs, or create
            persistent accounts.
          </p>
        </div>
      </section>
    </div>
  );
}
