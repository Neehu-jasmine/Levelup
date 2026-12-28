import type { Metadata, Viewport } from "next";
import {
  Anek_Bangla,
  Anek_Devanagari,
  Anek_Gujarati,
  Anek_Gurmukhi,
  Anek_Kannada,
  Anek_Latin,
  Anek_Malayalam,
  Anek_Odia,
  Anek_Tamil,
  Anek_Telugu,
  Dela_Gothic_One,
} from "next/font/google";
import localFont from "next/font/local";
import type { ReactNode } from "react";
import { Providers } from "@/components/Providers";
import "./globals.css";

const anek = Anek_Latin({ subsets: ["latin"], axes: ["wdth"], variable: "--font-anek" });
const anekTelugu = Anek_Telugu({ subsets: ["telugu"], variable: "--font-anek-telugu" });
const anekDevanagari = Anek_Devanagari({
  subsets: ["devanagari"],
  variable: "--font-anek-devanagari",
});
// Fetched only when a page shows that script.
const anekBangla = Anek_Bangla({ subsets: ["bengali"], variable: "--font-anek-bangla", preload: false });
const anekGujarati = Anek_Gujarati({ subsets: ["gujarati"], variable: "--font-anek-gujarati", preload: false });
const anekGurmukhi = Anek_Gurmukhi({ subsets: ["gurmukhi"], variable: "--font-anek-gurmukhi", preload: false });
const anekKannada = Anek_Kannada({ subsets: ["kannada"], variable: "--font-anek-kannada", preload: false });
const anekMalayalam = Anek_Malayalam({ subsets: ["malayalam"], variable: "--font-anek-malayalam", preload: false });
const anekOdia = Anek_Odia({ subsets: ["oriya"], variable: "--font-anek-odia", preload: false });
const anekTamil = Anek_Tamil({ subsets: ["tamil"], variable: "--font-anek-tamil", preload: false });
// The lettering of the comic pages. Other scripts use the heaviest Anek instead.
const comic = Dela_Gothic_One({ weight: "400", subsets: ["latin"], variable: "--font-dela", preload: false });
const pixel = localFont({
  src: "./fonts/jersey-20.woff2",
  weight: "400 700",
  variable: "--font-jersey",
  declarations: [{ prop: "size-adjust", value: "116%" }],
});
const fonts = [
  pixel, comic, anek, anekTelugu, anekDevanagari,
  anekBangla, anekGujarati, anekGurmukhi, anekKannada, anekMalayalam, anekOdia, anekTamil,
];

export const metadata: Metadata = {
  manifest: "/manifest.json",
  appleWebApp: { title: "LEVELUP" },
  icons: { apple: "/icons/app-192.png" },
  title: "LEVELUP: your real life is your main quest",
  description:
    "A voice-first fitness RPG. Tell your mentor your excuse in English, Hinglish or ten Indian languages, and get roasted into moving.",
};
export const viewport: Viewport = { themeColor: "#1b2160" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={fonts.map((font) => font.variable).join(" ")}>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
