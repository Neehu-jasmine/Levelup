import type { Metadata, Viewport } from "next";
import {
  Anek_Devanagari,
  Anek_Latin,
  Anek_Telugu,
  Dela_Gothic_One,
  IM_Fell_English,
  Pixelify_Sans,
  Saira,
} from "next/font/google";
import type { ReactNode } from "react";
import { Providers } from "@/components/Providers";
import "./globals.css";

const anek = Anek_Latin({ subsets: ["latin"], axes: ["wdth"], variable: "--font-anek" });
const anekTelugu = Anek_Telugu({ subsets: ["telugu"], variable: "--font-anek-telugu" });
const anekDevanagari = Anek_Devanagari({
  subsets: ["devanagari"],
  variable: "--font-anek-devanagari",
});
const dela = Dela_Gothic_One({ subsets: ["latin"], weight: "400", variable: "--font-dela" });
const fell = IM_Fell_English({
  subsets: ["latin"],
  weight: "400",
  style: ["normal", "italic"],
  variable: "--font-fell",
});
const saira = Saira({ subsets: ["latin"], axes: ["wdth"], variable: "--font-saira" });
const pixel = Pixelify_Sans({ subsets: ["latin"], variable: "--font-pixelify" });
const fonts = [pixel, anek, anekTelugu, anekDevanagari, dela, fell, saira];

export const metadata: Metadata = {
  title: "LEVELUP: your real life is your main quest",
  description:
    "A voice-first fitness RPG. Tell your mentor your excuse in English, Hindi, Telugu or Hinglish, and get roasted into moving.",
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
