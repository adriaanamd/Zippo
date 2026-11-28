import { RIDER_NEARBY_JOBS } from "@/mock/rider";
import { JobOfferCard } from "@/components/rider/JobOfferCard";
import { ActiveRiderJobCard } from "@/components/rider/ActiveRiderJobCard";

type RiderJobsTabProps = {
  jobAccepted: boolean;
  onAcceptJob: () => void;
};

export function RiderJobsTab({ jobAccepted, onAcceptJob }: RiderJobsTabProps) {
  return (
    <>
      {jobAccepted ? <ActiveRiderJobCard /> : <JobOfferCard onAccept={onAcceptJob} />}
      <section className="data-card rider-queue">
        <div className="card-heading">
          <div>
            <span className="eyebrow">Upcoming</span>
            <h2>Available nearby jobs</h2>
          </div>
          <span className="status-pill">2 offers</span>
        </div>
        {RIDER_NEARBY_JOBS.map((job) => (
          <div className="rider-job-row" key={job.vendor}>
            <span className="route-dot" />
            <div>
              <strong>
                {job.vendor} → {job.area}
              </strong>
              <small>{job.distance} · Offer details shown before acceptance</small>
            </div>
            <b>{job.pay}</b>
          </div>
        ))}
      </section>
    </>
  );
}
