"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Awakening } from "@/components/Awakening";
import { Boss, BossStage, Celebration } from "@/components/Boss";
import { CardReveal } from "@/components/CardReveal";
import { Dreams } from "@/components/Dreams";
import { Gym } from "@/components/Gym";
import { GuildHall, GuildWins } from "@/components/GuildHall";
import { Habits } from "@/components/Habits";
import { Home, HomeStage } from "@/components/Home";
import { JourneyBoard } from "@/components/Journey";
import { Mentor, MentorStage } from "@/components/Mentor";
import { Promises } from "@/components/Promise";
import { PaperShell, Shell, WideShell } from "@/components/Shell";
import { Quests, QuestWins } from "@/components/Quests";
import { Recovery } from "@/components/Recovery";
import { Steps } from "@/components/Steps";
import { Train } from "@/components/Train";
import { type Page, You } from "@/components/You";
import { ApiError, type Dashboard, getDashboard } from "@/lib/api";
import { keepInvite, keptInvite } from "@/lib/guild";
import { type GymPage, type HabitPage, useView } from "@/lib/navigation";
import { useVoice } from "@/lib/voice";
import { setLanguage, t, useLanguage } from "@/lib/text";

export default function Play() {
  useLanguage();
  const [invited, setInvited] = useState(false);
  useEffect(() => {
    keepInvite();
    setInvited(keptInvite() !== null);
  }, []);
  const { data, error, refetch, isFetching } = useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboard,
    retry: (count, error) => !(error instanceof ApiError && error.status === 401) && count < 2,
  });
  if (data) return <><Game data={data} /><Celebration data={data} /><QuestWins data={data} />{data.guild && <GuildWins data={data} guild={data.guild} />}</>;
  if (!error) return <Message title={t("Finding your mentor")} />;
  if (error instanceof ApiError && error.status === 401) {
    return (
      <Message title={t("You don’t have a character yet")}>
        {invited && <p className="max-w-md text-lg leading-snug font-bold sm:text-center">{t("A friend has invited you to their squad. Make your character or sign in, and the invite will be waiting on your home screen.")}</p>}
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
  const nav = useView();
  return <><Screen data={data} nav={nav} /><CardReveal data={data} onCollection={() => nav.go("you", "trophies")} /></>;
}

function Screen({ data, nav: { view: { tab, page }, go, back, leave, guard } }: { data: Dashboard; nav: ReturnType<typeof useView> }) {
  const hush = useVoice((voice) => voice.hush);
  useEffect(() => void setLanguage(data.player.language), [data.player.language]);
  useEffect(() => {
    window.scrollTo(0, 0);
    return hush;
  }, [tab, hush]);
  const action = useVoice((voice) => voice.action);
  useEffect(() => {
    if (action?.do === "open") go(action.tab);
  }, [action, go]);

  if (data.comeback?.welcome && tab === "home") return <Awakening data={data} onTab={go} />;
  if (tab === "train") return <Train key={data.mission.id} data={data} onTab={go} onBack={back} onLeave={leave} guard={guard} onTrophies={() => go("you", "trophies")} onGym={() => go("gym")} />;
  if (tab === "gym") return <Gym data={data} page={page as GymPage} onPage={(next) => go("gym", next)} onTab={go} onBack={back} onLeave={leave} guard={guard} onTrophies={() => go("you", "trophies")} />;
  if (tab === "recovery") return <Recovery data={data} onTab={go} onBack={back} onGym={() => go("gym")} onTrain={() => go("train")} />;
  if (tab === "habits") return <Habits data={data} page={page as HabitPage} onPage={(next) => go("habits", next)} onTab={go} onBack={back} />;
  if (tab === "steps") return <Steps data={data} onTab={go} onBack={back} />;
  if (tab === "journey") {
    return (
      <PaperShell data={data} tab={tab} onTab={go} onBack={back}>
        <JourneyBoard data={data} onTrain={() => go("train")} onMentor={() => go("mentor")} />
      </PaperShell>
    );
  }
  if (tab === "quests") {
    return (
      <WideShell data={data} tab={tab} onTab={go} onBack={back}>
        <Quests data={data} onTrain={() => go("train")} onGym={() => go("gym")} onSteps={() => go("steps")} onMentor={() => go("mentor")} />
      </WideShell>
    );
  }
  if (tab === "guild") {
    return (
      <WideShell data={data} tab={tab} onTab={go} onBack={back}>
        <GuildHall data={data} onTrain={() => go("train")} onGym={() => go("gym")} />
      </WideShell>
    );
  }
  if (tab === "you") {
    return (
      <WideShell data={data} tab={tab} onTab={go} onBack={back}>
        <You data={data} page={page as Page} onPage={(page) => go("you", page)} />
      </WideShell>
    );
  }
  if (tab === "mentor") {
    return (
      <Shell data={data} tab={tab} onTab={go} onBack={back} stage={<MentorStage data={data} />}>
        <Mentor data={data} onTrain={() => go("train")} />
      </Shell>
    );
  }
  if (tab === "dreams") {
    return (
      <Shell data={data} tab={tab} onTab={go} onBack={back} stage={<HomeStage data={data} />}>
        <Dreams data={data} />
      </Shell>
    );
  }
  if (tab === "boss") {
    return (
      <Shell data={data} tab={tab} onTab={go} onBack={back} stage={<BossStage data={data} />}>
        <Boss data={data} onTrain={() => go("train")} onGym={() => go("gym")} />
      </Shell>
    );
  }
  if (tab === "promise") {
    return (
      <Shell data={data} tab={tab} onTab={go} onBack={back} stage={<MentorStage data={data} />}>
        <Promises data={data} onTrain={() => go("train")} />
      </Shell>
    );
  }
  return (
    <Shell data={data} tab={tab} onTab={go} stage={<HomeStage data={data} exit />}>
      <Home data={data} onStart={() => go("train")} onVisit={() => go("gym", "visit")} onSave={() => go("you", "settings")} onGo={go} />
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
