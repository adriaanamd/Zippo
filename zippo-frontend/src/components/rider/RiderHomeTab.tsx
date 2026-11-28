import { JobOfferCard } from "@/components/rider/JobOfferCard";
import { ActiveRiderJobCard } from "@/components/rider/ActiveRiderJobCard";

type RiderHomeTabProps = {
  online: boolean;
  jobAccepted: boolean;
  onAcceptJob: () => void;
  onOpenCash: () => void;
};

export function RiderHomeTab({ online, jobAccepted, onAcceptJob, onOpenCash }: RiderHomeTabProps) {
  return (
    <>
      <div className="rider-stats">
        <div>
          <span>Jobs today</span>
          <strong>4</strong>
        </div>
        <div>
          <span>Earnings est.</span>
          <strong>₱420</strong>
        </div>
        <div>
          <span>Cash held</span>
          <strong>₱1,080</strong>
          <small>₱5,000 demo cap</small>
        </div>
      </div>
      {!online && (
        <section className="offline-card">
          <strong>You’re currently offline</strong>
          <p>Go online to receive job offers. Active jobs and cash records remain available.</p>
        </section>
      )}
      {online && !jobAccepted && <JobOfferCard onAccept={onAcceptJob} />}
      {jobAccepted && <ActiveRiderJobCard />}
      <div className="cash-alert">
        <div>
          <span>End-of-shift cash</span>
          <strong>₱1,080 pending remittance</strong>
        </div>
        <button onClick={onOpenCash}>View cash ledger</button>
      </div>
    </>
  );
}
