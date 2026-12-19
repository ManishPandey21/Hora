import type { Metadata } from "next";
import "./globals.css";
import { LanguageProvider } from "@/i18n";
import VanshavaliBar from "@/components/VanshavaliBar";

export const metadata: Metadata = {
  title: "Jyotish Kundali — Vedic Birth Chart & Parashara Predictions",
  description:
    "High-precision sidereal Vedic birth chart (Kundali) with Parashara (BPHS) predictions, Vimshottari Dasha, divisional charts and yoga analysis.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">
        <LanguageProvider>
          <VanshavaliBar />
          {children}
        </LanguageProvider>
      </body>
    </html>
  );
}
