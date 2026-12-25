"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Dreams } from "@/components/Dreams";
import { Home, HomeStage } from "@/components/Home";
import { JourneyBoard } from "@/components/Journey";
import { Mentor, MentorStage } from "@/components/Mentor";
import { Promises } from "@/components/Promise";
import { PaperShell, Shell, type Tab, WideShell } from "@/components/Shell";
import { Train } from "@/components/Train";
import { type Page, You } from "@/components/You";
import { ApiError, type Dashboard, getDashboard } from "@/lib/api";
import { useVoice } from "@/lib/voice";
import { setLanguage, t, useLanguage } from "@/lib/text";

export default function Play() {
  useLanguage();
  const { data, error, refetch, isFetching } = useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboard,
    retry: (count, error) => !(error instanceof ApiError && error.status === 401) && count < 2,
  });
  if (data) return <Game data={data} />;
  if (!error) return <Message title={t("Finding your mentor")} />;
  if (error instanceof ApiError && error.status === 401) {
    return (
      <Message title={t("You don’t have a character yet")}>
        <Link href="/start" className="gold-key">
          {t("Create your character")}
        </Link>
        <Link href="/sign-in" className="stone-key">
          {t("Sign in")}
        </Link>
      </Message>
    );
  }
  return (
    <Message title={error.message}>
      <button type="button" disabled={isFetching} onClick={() => refetch()} className="gold-key">
        {t("Try again")}
      </button>
    </Message>
  );
}

function Game({ data }: { data: Dashboard }) {
  const [tab, setTab] = useState<Tab>("home");
  const [page, setPage] = useState<Page>("trophies");
  const hush = useVoice((voice) => voice.hush);
  useEffect(() => void setLanguage(data.player.language), [data.player.language]);
  useEffect(() => {
    window.scrollTo(0, 0);
    return hush;
  }, [tab, hush]);

  function open(page: Page) {
    setPage(page);
    setTab("you");
  }

  if (tab === "train") return <Train key={data.mission.id} data={data} onTab={setTab} onTrophies={() => open("trophies")} />;
  if (tab === "journey") {
    return (
      <PaperShell data={data} tab={tab} onTab={setTab}>
        <JourneyBoard data={data} onTrain={() => setTab("train")} onMentor={() => setTab("mentor")} />
      </PaperShell>
    );
  }
  if (tab === "you") {
    return (
      <WideShell data={data} tab={tab} onTab={setTab}>
        <You data={data} page={page} onPage={setPage} />
      </WideShell>
    );
  }
  if (tab === "mentor") {
    return (
      <Shell data={data} tab={tab} onTab={setTab} stage={<MentorStage data={data} />}>
        <Mentor data={data} onTrain={() => setTab("train")} />
      </Shell>
    );
  }
  if (tab === "dreams") {
    return (
      <Shell data={data} tab={tab} onTab={setTab} stage={<HomeStage data={data} />}>
        <Dreams data={data} />
      </Shell>
    );
  }
  if (tab === "promise") {
    return (
      <Shell data={data} tab={tab} onTab={setTab} stage={<MentorStage data={data} />}>
        <Promises data={data} onTrain={() => setTab("train")} />
      </Shell>
    );
  }
  return (
    <Shell data={data} tab={tab} onTab={setTab} stage={<HomeStage data={data} />}>
      <Home data={data} onStart={() => setTab("train")} onPromise={() => setTab("promise")} onDreams={() => setTab("dreams")} onJourney={() => setTab("journey")} onChallenges={() => open("challenges")} />
    </Shell>
  );
}

function Message({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <main className="grid min-h-dvh content-center justify-items-start gap-7 bg-[url(/art/sky.webp)] bg-cover bg-bottom p-6 text-white sm:justify-items-center">
      <h1 className="font-pixel text-4xl font-bold [text-shadow:0_4px_0_#0b1a4d]">{title}</h1>
      {children}
    </main>
  );
}
