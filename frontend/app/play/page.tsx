"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Home, HomeStage } from "@/components/Home";
import { Mentor, MentorStage } from "@/components/Mentor";
import { Shell, type Tab } from "@/components/Shell";
import { Train } from "@/components/Train";
import { ApiError, type Dashboard, getDashboard } from "@/lib/api";
import { useVoice } from "@/lib/voice";

export default function Play() {
  const { data, error, refetch, isFetching } = useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboard,
    retry: (count, error) => !(error instanceof ApiError && error.status === 401) && count < 2,
  });
  if (data) return <Game key={data.mission.id} data={data} />;
  if (!error) return <Message title="Finding your mentor" />;
  if (error instanceof ApiError && error.status === 401) {
    return (
      <Message title="You don’t have a character yet">
        <Link href="/start" className="rounded-md bg-verdict px-6 py-3.5 text-lg font-bold text-white">
          Create your character
        </Link>
      </Message>
    );
  }
  return (
    <Message title={error.message}>
      <button type="button" disabled={isFetching} onClick={() => refetch()} className="rounded-md bg-ink px-6 py-3.5 text-lg font-bold text-white">
        Try again
      </button>
    </Message>
  );
}

function Game({ data }: { data: Dashboard }) {
  const [tab, setTab] = useState<Tab>("home");
  const hush = useVoice((voice) => voice.hush);
  useEffect(() => {
    window.scrollTo(0, 0);
    return hush;
  }, [tab, hush]);

  if (tab === "train") return <Train data={data} onTab={setTab} />;
  if (tab === "mentor") {
    return (
      <Shell data={data} tab={tab} onTab={setTab} stage={<MentorStage data={data} />}>
        <Mentor data={data} onTrain={() => setTab("train")} />
      </Shell>
    );
  }
  return (
    <Shell data={data} tab={tab} onTab={setTab} stage={<HomeStage data={data} />}>
      <Home data={data} onStart={() => setTab("train")} />
    </Shell>
  );
}

function Message({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <main className="grid min-h-dvh content-center justify-items-start gap-6 p-6 sm:justify-items-center">
      <h1 className="text-3xl font-extrabold">{title}</h1>
      {children}
    </main>
  );
}
