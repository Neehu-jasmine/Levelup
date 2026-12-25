import type { Metadata, Viewport } from "next";
import {
  Anek_Devanagari,
  Anek_Latin,
  Anek_Telugu,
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
const pixel = localFont({
  src: "./fonts/jersey-20.woff2",
  weight: "400 700",
  variable: "--font-jersey",
  declarations: [{ prop: "size-adjust", value: "116%" }],
});
const fonts = [pixel, anek, anekTelugu, anekDevanagari];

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
