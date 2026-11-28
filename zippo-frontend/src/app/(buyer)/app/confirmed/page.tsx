import { redirect } from "next/navigation";

export default function LegacyConfirmedPage() {
  redirect("/app/orders");
}
