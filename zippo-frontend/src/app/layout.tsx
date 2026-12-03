import type { Metadata, Viewport } from "next";
import "@/index.css";
import { AppProviders } from "@/providers/AppProviders";

export const metadata: Metadata = {
  title: "Zippo",
  description: "Thoughtful gifts from local shops in Olongapo City.",
  manifest: "/manifest.webmanifest",
  icons: {
    icon: "/favicon.png",
    apple: "/apple-touch-icon.png",
  },
  appleWebApp: {
    capable: true,
    title: "ZIPPO",
    statusBarStyle: "default",
  },
};

export const viewport: Viewport = {
  themeColor: "#8b1520",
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
