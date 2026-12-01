import { GiftDetailView } from "@/components/gift/GiftDetailView";

type GiftDetailPageProps = {
  params: Promise<{ id: string }>;
};

export default async function GiftDetailPage({ params }: GiftDetailPageProps) {
  const { id } = await params;
  return <GiftDetailView productId={id} />;
}
