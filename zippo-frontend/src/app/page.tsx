import { PublicHeader } from "@/components/layout/PublicHeader";
import { PublicFooter } from "@/components/layout/PublicFooter";
import { HeroSection } from "@/components/landing/HeroSection";
import { OccasionsSection } from "@/components/landing/OccasionsSection";
import { FeaturedGiftsSection } from "@/components/landing/FeaturedGiftsSection";
import { StepsSection } from "@/components/landing/StepsSection";
import { LocalImpactSection } from "@/components/landing/LocalImpactSection";

export default function LandingPage() {
  return (
    <>
      <PublicHeader />
      <main>
        <HeroSection />
        <OccasionsSection />
        <FeaturedGiftsSection />
        <StepsSection />
        <LocalImpactSection />
      </main>
      <PublicFooter />
    </>
  );
}
