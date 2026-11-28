import type { Metadata } from "next";
import "@/index.css";
import { AppProviders } from "@/providers/AppProviders";

export const metadata: Metadata = {
  title: "Zippo",
  description: "Thoughtful gifts from local shops in Olongapo City.",
  icons: {
    icon: "/favicon.png",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <AppProviders>
          <div className="min-h-screen overflow-x-hidden">{children}</div>
        </AppProviders>
      </body>
    </html>
  );
}
