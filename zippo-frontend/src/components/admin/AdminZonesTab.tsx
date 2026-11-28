"use client";

import { useState } from "react";
import { ADMIN_ZONES } from "@/mock/admin";
import {
  buttonClass,
  cardHeadingClass,
  dataCardClass,
  eyebrowClass,
} from "@/lib/styles/primitives";
import { MockMap } from "@/components/ui/MockMap";
import { StatusPill } from "@/components/ui/StatusPill";

export function AdminZonesTab() {
  const [zone, setZone] = useState("Central Olongapo");

  return (
    <div className="grid grid-cols-[1.55fr_0.75fr] gap-[18px] max-tablet:grid-cols-1">
      <section className={dataCardClass}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Mock service map</span>
            <h2 className="m-0 text-[23px]">{zone}</h2>
          </div>
          <StatusPill>No real routability</StatusPill>
        </div>
        <MockMap
          variant="dispatch"
          showZoneShape
          badge="Illustrative service boundary"
          pins={[{ label: "Z", className: "left-[25%] top-[35%]" }]}
        />
      </section>
      <aside className={dataCardClass}>
        <span className={eyebrowClass()}>Zone controls</span>
        <h2 className="mb-[7px] text-[23px]">Fee bands</h2>
        {ADMIN_ZONES.map((item) => {
          const active = zone === item.name;
          return (
            <button
              className={`mb-2 flex w-full items-center justify-between rounded-[8px] border p-3 text-left ${
                active ? "border-burgundy bg-rose" : "border-line bg-white"
              }`}
              onClick={() => setZone(item.name)}
              key={item.name}
            >
              <span className="flex flex-col text-[9px]">
                <strong>{item.name}</strong>
                <small className="mt-[3px] text-[7px] text-muted">{item.feeNote}</small>
              </span>
              <b className="text-[7px] text-burgundy">{active ? "Selected" : "View"}</b>
            </button>
          );
        })}
        <button className={buttonClass({ full: true })}>Save zone version</button>
      </aside>
    </div>
  );
}
