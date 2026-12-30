import "./global.css";
import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Svara", description: "A tabla that follows you." };
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    // the room marks this element before the first paint, for those who have been here
    <html lang="en" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
