import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "ZIPPO — Gifting & Rider Dispatch",
    short_name: "ZIPPO",
    description: "Thoughtful gifts and on-time local delivery in Olongapo City.",
    start_url: "/rider/dashboard",
    display: "standalone",
    background_color: "#fafafa",
    theme_color: "#8b1520",
    icons: [
      {
        src: "/favicon.png",
        sizes: "192x192",
        type: "image/png",
      },
      {
        src: "/favicon.png",
        sizes: "512x512",
        type: "image/png",
      },
    ],
  };
}
