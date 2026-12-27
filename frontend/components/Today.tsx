"use client";

import type { Dashboard } from "@/lib/api";
import { amountOf } from "@/lib/habits";
import { plural, t } from "@/lib/text";
import { HabitRow, Line, Mark } from "./HabitRow";
import { Icon } from "./Icon";
import type { Tab } from "./Shell";

/** Everything there is to do today in one list: the training, today's habits and the steps. */
export function Today({ data, onGo }: { data: Dashboard; onGo: (tab: Tab) => void }) {
  const { mission, gym, score, steps } = data;
  // Exercise is the first line already, and a walking habit counts the same steps as the goal.
  const habits = data.habits.today.filter(({ category }) => category !== "exercise");
  const trained = mission.completed || Boolean(gym?.done_today);
  const training = trained ? "done" : score.resting_today ? "rest" : score.training_day ? "open" : "free";
  const walk = steps.goal > 0 && !habits.some(({ category }) => category === "walking");
  const states = [training, ...habits.map(({ state }) => state), ...(walk ? [steps.met ? "done" : steps.paused ? "rest" : "open"] : [])];
  const done = states.filter((state) => state === "done").length;
  const left = states.filter((state) => state === "open").length;

  return (
    <section aria-labelledby="today" className="slate grid gap-2 p-5">
      <div className="flex items-center justify-between gap-4">
        <h2 id="today" className="font-pixel text-xl leading-tight font-bold">{t("Today")}</h2>
        {done + left > 0 && <p className={`plate shrink-0 font-pixel font-semibold ${left ? "" : "plate-gold"}`}>{left ? t("{done} of {total}", { done, total: done + left }) : t("All done")}</p>}
      </div>
      <ul className="grid divide-y-2 divide-[#fff2]">
        <li>
          <button type="button" onClick={() => onGo("train")} className="w-full">
            <Line
              icon="train"
              title={gym?.done_today && !mission.completed ? t(gym.done_today) : mission.title}
              note={training === "done" ? t("Done for today")
                : training === "rest" ? t("Rest day, so nothing is asked of you")
                  : training === "free" ? t("Your day off. Only if you feel like it.")
                    : gym ? t("{n} min, or {name} at the gym", { n: mission.minutes, name: t(gym.name) }) : t("{n} min", { n: mission.minutes })}
            >
              <Mark done={trained} rest={training === "rest"} />
            </Line>
          </button>
        </li>
        {habits.map((habit) => <li key={habit.id}><HabitRow habit={habit} day={data.habits.day} onGo={onGo} /></li>)}
        {walk && (
          <li>
            <button type="button" onClick={() => onGo("steps")} className="w-full">
              <Line icon="steps" title={t("Steps")} note={steps.paused ? t("Rest day, so nothing is asked of you") : t("{done} of {total}", { done: steps.count, total: amountOf("steps", steps.goal) })}>
                <Mark done={steps.met} rest={steps.paused && !steps.met} />
              </Line>
            </button>
          </li>
        )}
      </ul>
      <button type="button" onClick={() => onGo("habits")} className="group flex min-h-11 items-center justify-between gap-4 text-left">
        <span className="leading-snug">
          <span className="font-bold underline underline-offset-4">{data.habits.count ? t("My habits") : t("Add a habit")}</span>
          {data.habits.count === 0 && <span className="block text-sm text-[var(--soft)]">{t("Water, sleep, stretching or something of your own")}</span>}
          {data.habits.count > 0 && left > 0 && <span className="block text-sm text-[var(--soft)]">{plural(left, "{n} thing left today", "{n} things left today")}</span>}
        </span>
        <Icon name="send" className="size-5 shrink-0 transition-transform group-hover:translate-x-1" />
      </button>
    </section>
  );
}
