import { RIDER_HISTORY_JOBS } from "@/mock/rider";
import { CheckIcon } from "@/components/icons/CheckIcon";

export function RiderHistoryTab() {
  return (
    <section className="data-card">
      <div className="card-heading">
        <div>
          <span className="eyebrow">Past 30 days</span>
          <h2>Completed jobs</h2>
        </div>
        <button className="row-action">Filter</button>
      </div>
      {RIDER_HISTORY_JOBS.map((item) => (
        <div className="history-row" key={item.orderId}>
          <span className="success-mini">
            <CheckIcon />
          </span>
          <div>
            <strong>{item.orderId}</strong>
            <p>{item.route}</p>
            <small>{item.timestamp}</small>
          </div>
          <b>{item.pay}</b>
        </div>
      ))}
    </section>
  );
}
