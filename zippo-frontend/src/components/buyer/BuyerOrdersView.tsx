"use client";

import { useRouter } from "next/navigation";
import { ORDER_TIMELINE_STEPS } from "@/mock/orders";
import { buttonClass, eyebrowClass } from "@/lib/styles/primitives";
import { CheckIcon } from "@/components/icons/CheckIcon";
import { MockMap } from "@/components/ui/MockMap";
import { StatusPill } from "@/components/ui/StatusPill";

export function BuyerOrdersView() {
  const router = useRouter();

  return (
    <div className="mx-auto max-w-[1060px] px-7 pb-[100px] pt-[54px] max-mobile:px-[15px] max-mobile:pb-[90px] max-mobile:pt-[35px]">
      <div className="mb-[30px] flex items-end justify-between max-mobile:flex-col max-mobile:items-start max-mobile:gap-[15px]">
        <div>
          <span className={eyebrowClass()}>Your account</span>
          <h1 className="mb-2 font-serif text-[42px] font-normal max-mobile:text-[34px]">
            Orders & delivery
          </h1>
          <p className="text-[12px] leading-[1.7] text-muted">
            Follow fulfillment and COD status independently.
          </p>
        </div>
        <button className={buttonClass()} onClick={() => router.push("/app/gift")}>
          Send another gift
        </button>
      </div>
      <div className="grid grid-cols-[1.1fr_0.9fr] overflow-hidden rounded-[15px] border border-line bg-white max-mobile:grid-cols-1">
        <div className="p-[35px]">
          <StatusPill>Preparing</StatusPill>
          <small className="ml-2.5 text-muted">Order ZP-240118</small>
          <h2 className="mb-[5px] mt-[25px]">Blush Garden Bouquet</h2>
          <p className="text-[11px] text-muted">Harbor Blooms · Today, estimated 2:00–3:00 PM</p>
          <div className="mt-[38px] grid grid-cols-5">
            {ORDER_TIMELINE_STEPS.map((step, i) => {
              const done = i < 3;
              return (
                <div
                  className={`relative text-center before:absolute before:-left-1/2 before:top-2 before:h-0.5 before:w-full before:content-[''] first:before:hidden ${
                    done ? "before:bg-burgundy" : "before:bg-[#ddd]"
                  }`}
                  key={step}
                >
                  <i
                    className={`relative z-[1] mx-auto grid h-[18px] w-[18px] place-items-center rounded-full [&_svg]:w-2.5 ${
                      done ? "bg-burgundy text-white" : "bg-[#ddd]"
                    }`}
                  >
                    {i < 2 ? <CheckIcon /> : ""}
                  </i>
                  <span className="mt-[7px] block text-[8px] max-mobile:text-[6px]">{step}</span>
                </div>
              );
            })}
          </div>
        </div>
        <MockMap
          pins={[
            { label: "V", className: "left-[25%] top-[35%]" },
            { label: "D", className: "left-[70%] top-[60%]" },
          ]}
        >
          <div className="absolute bottom-[15px] left-[15px] right-[15px] z-[3] flex flex-col rounded-[9px] bg-white p-3 text-[10px]">
            <strong>Tracking starts after pickup</strong>
            <span className="mt-[3px] text-[8px] text-muted">
              Rider location is hidden for now.
            </span>
          </div>
        </MockMap>
      </div>
      <div className="mt-[18px] grid grid-cols-2 gap-[15px] max-mobile:grid-cols-1">
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">
            Fulfillment
          </span>
          <strong className="mt-[9px] block">Vendor is preparing your gift</strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">Estimated ready time: 1:35 PM</p>
        </div>
        <div className="rounded-[11px] border border-line bg-white p-5">
          <span className="block text-[8px] uppercase tracking-[0.1em] text-muted">Cash</span>
          <strong className="mt-[9px] block">Cash not yet collected</strong>
          <p className="mb-0 mt-[5px] block text-[9px] text-muted">Exact amount due: ₱555</p>
        </div>
      </div>
    </div>
  );
}
