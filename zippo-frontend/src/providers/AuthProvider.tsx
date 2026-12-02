"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  apiFetch,
  readStoredToken,
  readStoredUser,
  writeStoredAuth,
  type ApiUser,
  type AuthPayload,
} from "@/lib/api/client";

type AuthContextValue = {
  user: ApiUser | null;
  token: string | null;
  isHydrated: boolean;
  signIn: (email: string, password: string) => Promise<ApiUser>;
  registerBuyer: (fullName: string, email: string, password: string) => Promise<ApiUser>;
  registerVendor: (fullName: string, email: string, password: string) => Promise<ApiUser>;
  registerRider: (fullName: string, email: string, password: string) => Promise<ApiUser>;
  demoLogin: (role: "buyer" | "vendor" | "rider" | "admin") => Promise<ApiUser>;
  requestPhoneOtp: (phone: string) => Promise<void>;
  verifyPhoneOtp: (code: string) => Promise<ApiUser>;
  signOut: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<ApiUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isHydrated, setIsHydrated] = useState(false);

  useEffect(() => {
    setToken(readStoredToken());
    setUser(readStoredUser());
    setIsHydrated(true);
  }, []);

  const persistAuth = useCallback((payload: AuthPayload) => {
    setToken(payload.access_token);
    setUser(payload.user);
    writeStoredAuth(payload.access_token, payload.user);
    return payload.user;
  }, []);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const data = await apiFetch<AuthPayload>("/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, device_label: "web" }),
      });
      return persistAuth(data);
    },
    [persistAuth],
  );

  const registerBuyer = useCallback(
    async (fullName: string, email: string, password: string) => {
      const data = await apiFetch<AuthPayload>("/v1/auth/register", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, password, device_label: "web" }),
      });
      return persistAuth(data);
    },
    [persistAuth],
  );

  const registerVendor = useCallback(
    async (fullName: string, email: string, password: string) => {
      const data = await apiFetch<AuthPayload>("/v1/auth/register-vendor", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, password, device_label: "web" }),
      });
      return persistAuth(data);
    },
    [persistAuth],
  );

  const registerRider = useCallback(
    async (fullName: string, email: string, password: string) => {
      const data = await apiFetch<AuthPayload>("/v1/auth/register-rider", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, password, device_label: "web" }),
      });
      return persistAuth(data);
    },
    [persistAuth],
  );

  const demoLogin = useCallback(
    async (role: "buyer" | "vendor" | "rider" | "admin") => {
      const data = await apiFetch<AuthPayload>("/v1/auth/demo-login", {
        method: "POST",
        body: JSON.stringify({ role }),
      });
      return persistAuth(data);
    },
    [persistAuth],
  );

  const requestPhoneOtp = useCallback(async (phone: string) => {
    await apiFetch("/v1/me/phone/otp", {
      method: "POST",
      body: JSON.stringify({ phone }),
    });
  }, []);

  const verifyPhoneOtp = useCallback(async (code: string) => {
    const updated = await apiFetch<ApiUser>("/v1/me/phone/verify", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
    setUser(updated);
    writeStoredAuth(readStoredToken(), updated);
    return updated;
  }, []);

  const signOut = useCallback(() => {
    setToken(null);
    setUser(null);
    writeStoredAuth(null, null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isHydrated,
        signIn,
        registerBuyer,
        registerVendor,
        registerRider,
        demoLogin,
        requestPhoneOtp,
        verifyPhoneOtp,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
