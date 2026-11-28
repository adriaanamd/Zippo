import { RIDER_NEARBY_JOBS } from "@/mock/rider";
import { cardHeadingClass, dataCardClass, eyebrowClass } from "@/lib/styles/primitives";
import { StatusPill } from "@/components/ui/StatusPill";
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
      <section className={`${dataCardClass} mt-[15px]`}>
        <div className={cardHeadingClass}>
          <div>
            <span className={eyebrowClass()}>Upcoming</span>
            <h2 className="m-0 text-[23px]">Available nearby jobs</h2>
          </div>
          <StatusPill>2 offers</StatusPill>
        </div>
        {RIDER_NEARBY_JOBS.map((job) => (
          <div
            className="grid grid-cols-[10px_1fr_auto] items-center gap-2.5 border-t border-line py-3.5"
            key={job.vendor}
          >
            <span className="h-2 w-2 rounded-full bg-burgundy" />
            <div className="flex flex-col text-[9px]">
              <strong>
                {job.vendor} → {job.area}
              </strong>
              <small className="mt-1 text-[7px] text-muted">
                {job.distance} · Offer details shown before acceptance
              </small>
            </div>
            <b>{job.pay}</b>
          </div>
        ))}
      </section>
    </>
  );
}
