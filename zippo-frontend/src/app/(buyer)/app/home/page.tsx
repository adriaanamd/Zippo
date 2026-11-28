import { redirect } from "next/navigation";

export default function LegacyAppHomePage() {
  redirect("/app/recommendations");
}
