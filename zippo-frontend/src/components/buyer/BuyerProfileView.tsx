"use client";

import { useEffect, useState } from "react";
import { apiFetch, type ApiUser } from "@/lib/api/client";
import { useAuth } from "@/providers/AuthProvider";
import {
  buttonClass,
  dataCardClass,
  eyebrowClass,
  fieldInputClass,
  fieldLabelClass,
  preferenceRowClass,
  settingsLayoutClass,
} from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";

const PREFERENCE_ITEMS = [
  "Order status updates",
  "Delivery reminders",
  "Gift ideas and occasions",
] as const;

export function BuyerProfileView() {
  const { user: storedUser } = useAuth();
  const [me, setMe] = useState<ApiUser | null>(storedUser);
  const [sessionCount, setSessionCount] = useState<number>(1);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [userRes, sessionsRes] = await Promise.all([
          apiFetch<ApiUser>("/v1/me"),
          apiFetch<Array<{ id: string }>>("/v1/me/sessions"),
        ]);
        if (active) {
          setMe(userRes);
          setSessionCount(sessionsRes.length);
        }
      } catch {
        // Offline / unauthenticated fallback
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mb-[30px] flex items-end justify-between max-mobile:flex-col max-mobile:items-start max-mobile:gap-[15px]">
        <div>
          <span className={eyebrowClass()}>Buyer account</span>
          <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
            Profile & preferences
          </h1>
          <p className="text-[12px] leading-[1.7] text-muted">
            Manage contact details, addresses, notifications, and sessions.
          </p>
        </div>
      </div>
      <div className={settingsLayoutClass}>
        <section className={dataCardClass}>
          <span className={eyebrowClass()}>Personal details</span>
          <h2 className="mb-[7px] text-[23px]">{me?.full_name ?? "Mika Santos"}</h2>
          <div className="my-3 flex items-center gap-[7px] rounded-[8px] bg-[#eff8f2] p-2.5 text-[9px] text-forest [&_svg]:w-[13px]">
            <CheckIcon />
            <span>
              {me?.phone_verified ? "Mobile verified for COD orders" : "Verify phone for COD orders"}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-x-4 max-mobile:grid-cols-1">
            <label className={fieldLabelClass}>
              Full name
              <input className={fieldInputClass} defaultValue={me?.full_name ?? "Mika Santos"} />
            </label>
            <label className={fieldLabelClass}>
              Mobile
              <input className={fieldInputClass} defaultValue={me?.phone ?? "+63 917 ••• 2048"} />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Email
              <input className={fieldInputClass} defaultValue={me?.email ?? "mika@zippo.local"} />
            </label>
            <label className={`${fieldLabelClass} col-span-full max-mobile:col-auto`}>
              Default address
              <textarea
                className={`${fieldInputClass} min-h-[100px]`}
                defaultValue="Rizal Avenue, East Bajac-Bajac, Olongapo City"
              />
            </label>
          </div>
          <button
            className={buttonClass({ className: "mt-[25px]" })}
            onClick={() => setSaved(true)}
          >
            {saved ? "Changes saved" : "Save profile"}
          </button>
        </section>
        <aside className={dataCardClass}>
          <span className={eyebrowClass()}>Account controls</span>
          <h2 className="mb-[7px] text-[23px]">Preferences</h2>
          {PREFERENCE_ITEMS.map((item, i) => (
            <label className={preferenceRowClass} key={item}>
              <span className="flex flex-col">
                {item}
                <small className="mt-[3px] text-[7px] text-muted">
                  {i === 2 ? "Optional marketing" : "Recommended"}
                </small>
              </span>
              <input type="checkbox" defaultChecked={i < 2} />
            </label>
          ))}
          <hr className="my-[22px] border-0 border-t border-line" />
          <h3>Active sessions ({sessionCount})</h3>
          <div className="mb-3 flex items-center justify-between border-b border-line py-[13px]">
            <div className="flex flex-col text-[9px]">
              <strong>Current browser</strong>
              <small className="mt-[3px] text-[7px] text-muted">Olongapo City · Now</small>
            </div>
            <button className="border-0 bg-transparent text-[8px] font-bold text-burgundy">
              Revoke others
            </button>
          </div>
          <button className={buttonClass({ variant: "secondary", full: true })}>
            Change password
          </button>
        </aside>
      </div>
    </div>
  );
}
