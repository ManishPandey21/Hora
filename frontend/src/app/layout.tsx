import type { Metadata } from "next";
import "./globals.css";
import { LanguageProvider } from "@/i18n";

export const metadata: Metadata = {
  title: "Jyotish Kundali — Vedic Birth Chart & Parashara Predictions",
  description:
    "High-precision sidereal Vedic birth chart (Kundali) with Parashara (BPHS) predictions, Vimshottari Dasha, divisional charts and yoga analysis.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">
        {(process.env.NEXT_PUBLIC_VANSHAVALI_URL || process.env.NEXT_PUBLIC_BASE_PATH) && (
          <nav aria-label="Vanshavali" className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-sm">
            <a href={process.env.NEXT_PUBLIC_VANSHAVALI_URL || "/"} className="font-medium text-amber-900 hover:underline">← Vanshavali</a>
          </nav>
        )}
        <LanguageProvider>{children}</LanguageProvider>
      </body>
    </html>
  );
}
