import { redirect } from "next/navigation";

type LegacyGiftDetailPageProps = {
  params: Promise<{ id: string }>;
};

export default async function LegacyGiftDetailPage({ params }: LegacyGiftDetailPageProps) {
  const { id } = await params;
  redirect(`/app/gifts/${id}`);
}
