"use client";

import { useQuery } from "@tanstack/react-query";
import { type Dashboard, getStats } from "@/lib/api";
import { plural, t } from "@/lib/text";
import { Art } from "./Art";
import { BackButton } from "./BackButton";

/** The page before a fight: this week's boss against the player, with their real record. */
export function Versus({ data, onFight, onBack, starting, problem }: {
  data: Dashboard;
  onFight: () => void;
  onBack: () => void;
  starting: boolean;
  problem?: string;
}) {
  const { boss, player, score, mission } = data;
  // The fight never waits for this. Without it, only the streak is missing.
  const { data: stats } = useQuery({ queryKey: ["stats", data.progress], queryFn: getStats });
  const fought = score.you + score.rival;
  return (
    <main data-world={player.universe} data-look="comic" className="versus">
      <span aria-hidden className="versus-theirs" />
      <span aria-hidden className="versus-ours" />
      <Art name={`boss-${player.universe}`} className="versus-boss" />
      <Art name={`avatar-${player.avatar}`} className="versus-player" />
      <header className="versus-top">
        <BackButton onClick={onBack} />
        <p className="versus-round">{t("Round {n}", { n: fought + 1 })}</p>
      </header>
      <h1 className="sr-only">{boss.name} VS {player.nickname}</h1>
      <p aria-hidden className="versus-enemy">{boss.name.replace("-", "\u2060-\u2060")}</p>
      <p aria-hidden className="versus-vs">VS</p>
      <div className="versus-record">
        <p aria-hidden className={`versus-name ${player.nickname.length > 9 ? "versus-long" : ""}`}>{player.nickname}</p>
        {fought > 0 && <p>{plural(score.you, "{n} win", "{n} wins")}, {plural(score.rival, "{n} loss", "{n} losses")}</p>}
        {stats && stats.streak > 0 && <p>{plural(stats.streak, "{n} day in a row", "{n} days in a row")}</p>}
      </div>
      <div className="versus-bar">
        <p role="alert" className="font-bold text-white empty:hidden">{problem}</p>
        <button type="button" autoFocus disabled={starting} onClick={onFight} className="versus-fight">
          <span className="versus-word">{t("Fight")}</span>
          <span>{t("{n} minutes", { n: mission.minutes })}</span>
        </button>
      </div>
    </main>
  );
}
