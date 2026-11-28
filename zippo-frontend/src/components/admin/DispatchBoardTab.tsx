import { ORDERS } from "@/mock/orders";

const DISPATCH_PINS = ["R", "R", "V", "D", "R", "V"] as const;

export function DispatchBoardTab() {
  return (
    <div className="dispatch-layout">
      <section className="data-card">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Olongapo service zone</span>
            <h2>Dispatch map</h2>
          </div>
          <span className="status-pill">12 riders online</span>
        </div>
        <div className="map-mock dispatch-map">
          <div className="road one" />
          <div className="road two" />
          <div className="road three" />
          {DISPATCH_PINS.map((pin, i) => (
            <span
              style={{ left: `${12 + i * 14}%`, top: `${20 + (i % 3) * 24}%` }}
              className="map-pin"
              key={i}
            >
              {pin}
            </span>
          ))}
          <div className="map-badge">Mock GPS · Not live tracking</div>
        </div>
      </section>
      <section className="data-card">
        <span className="eyebrow">Assignment queue</span>
        <h2>Unassigned & late-risk</h2>
        {ORDERS.slice(0, 3).map((order, i) => (
          <div className="dispatch-item" key={order.id}>
            <span className={`status-pill ${i === 0 ? "urgent" : ""}`}>
              {i === 0 ? "9 min slack" : "Needs rider"}
            </span>
            <strong>{order.id}</strong>
            <p>
              {order.vendor} → {order.window}
            </p>
            <button className="button full">{i === 0 ? "Reassign rider" : "Offer to rider"}</button>
          </div>
        ))}
      </section>
    </div>
  );
}
