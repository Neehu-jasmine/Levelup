import type { Metadata } from "next";
import { Inbox } from "@/components/Inbox";

export const metadata: Metadata = { title: "LEVELUP: players’ feedback", robots: { index: false } };

export default function Page() {
  return <Inbox />;
}
