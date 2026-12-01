import { Suspense } from "react";
import { RecommendationsView } from "@/components/catalog/RecommendationsView";

export default function RecommendationsPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-[1240px] px-8 py-16 text-[12px] text-muted">
          Loading gifts…
        </div>
      }
    >
      <RecommendationsView />
    </Suspense>
  );
}
