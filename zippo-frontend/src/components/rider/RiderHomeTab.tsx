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
      <div className="my-5 grid grid-cols-3 rounded-[12px] border border-line bg-white">
        <div className="flex flex-col border-r border-line p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Jobs today</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">4</strong>
        </div>
        <div className="flex flex-col border-r border-line p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Earnings est.</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">₱420</strong>
        </div>
        <div className="flex flex-col p-[17px] max-mobile:px-2 max-mobile:py-[11px]">
          <span className="text-[8px] text-muted">Cash held</span>
          <strong className="my-[5px] text-[20px] max-mobile:text-[15px]">₱1,080</strong>
          <small className="text-[8px] text-muted">₱5,000 demo cap</small>
        </div>
      </div>
      {!online && (
        <section className="my-5 rounded-[12px] border border-dashed border-[#d4ccca] bg-white p-[26px] text-center">
          <strong>You’re currently offline</strong>
          <p className="my-[7px] text-[9px] text-muted">
            Go online to receive job offers. Active jobs and cash records remain available.
          </p>
        </section>
      )}
      {online && !jobAccepted && <JobOfferCard onAccept={onAcceptJob} />}
      {jobAccepted && <ActiveRiderJobCard />}
      <div className="mt-[15px] flex items-center justify-between rounded-[10px] border border-[#eed8af] bg-[#fff9ee] p-[15px]">
        <div className="flex flex-col text-[9px]">
          <span className="mb-[3px] text-muted">End-of-shift cash</span>
          <strong>₱1,080 pending remittance</strong>
        </div>
        <button
          className="border-0 bg-transparent text-[9px] font-bold text-burgundy"
          onClick={onOpenCash}
        >
          View cash ledger
        </button>
      </div>
    </>
  );
}
