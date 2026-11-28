"use client";

import { useRouter } from "next/navigation";
import { ORDER_TIMELINE_STEPS } from "@/mock/orders";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function BuyerOrdersView() {
  const router = useRouter();

  return (
    <div className="orders-page">
      <div className="page-title">
        <div>
          <span className="eyebrow">Your account</span>
          <h1>Orders & delivery</h1>
          <p>Follow fulfillment and COD status independently.</p>
        </div>
        <button className="button" onClick={() => router.push("/app/gift")}>
          Send another gift
        </button>
      </div>
      <div className="active-order">
        <div className="order-info">
          <span className="status-pill">Preparing</span>
          <small>Order ZP-240118</small>
          <h2>Blush Garden Bouquet</h2>
          <p>Harbor Blooms · Today, estimated 2:00–3:00 PM</p>
          <div className="timeline">
            {ORDER_TIMELINE_STEPS.map((step, i) => (
              <div className={i < 3 ? "done" : ""} key={step}>
                <i>{i < 2 ? <CheckIcon /> : ""}</i>
                <span>{step}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="map-mock">
          <div className="road one" />
          <div className="road two" />
          <span className="map-pin vendor">V</span>
          <span className="map-pin drop">D</span>
          <div className="map-label">
            <strong>Tracking starts after pickup</strong>
            <span>Rider location is hidden for now.</span>
          </div>
        </div>
      </div>
      <div className="dual-status">
        <div>
          <span>Fulfillment</span>
          <strong>Vendor is preparing your gift</strong>
          <p>Estimated ready time: 1:35 PM</p>
        </div>
        <div>
          <span>Cash</span>
          <strong>Cash not yet collected</strong>
          <p>Exact amount due: ₱555</p>
        </div>
      </div>
    </div>
  );
}
