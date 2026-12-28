"use client";

import { type CSSProperties, type ReactNode, useRef, useState } from "react";
import { Art } from "@/components/Art";
import { COLLEGE, type Developer, DEVELOPERS } from "@/lib/developers";
import { t } from "@/lib/text";
import { Island } from "./Island";
import { Particles } from "./Particles";

/** The small square in front of a technology. Others get the colour of the frame. */
const TINTS: Record<string, string> = {
  Python: "#ffd343", "Sarvam AI": "#ff8a3d", Verilog: "#b784ff", HTML: "#f26a35", CSS: "#3f9be0", JavaScript: "#f7df1e", React: "#61dafb", Databases: "#a78bfa",
};
const STARS = [[12, 24, 0], [82, 7, -0.9], [88, 58, -1.7], [30, 12, -2.2]];

/** Where each developer sits in the picture, in shares of its width, and the side their card flies in from. */
const SEATS = [{ left: "1.500%", width: "37%", from: "-30vw" }, { left: "64%", width: "35%", from: "30vw" }];
const NIGHT = [[6, 62], [17, 78], [29, 90], [34, 66], [63, 88], [70, 70], [77, 93], [84, 60], [91, 82], [96, 71]];
const GLINTS = [[39.5, 56, 0], [44, 60, -1.1], [47.5, 55, -2.3], [62, 54, -0.6], [65.5, 57, -1.7], [2, 52, -2.8]];

/** The two people who made the game, at their campfire. A tap on one opens their card. */
export function Developers() {
  const sheet = useRef<HTMLDialogElement>(null);
  const [chosen, setChosen] = useState(0);
  const open = (index: number) => {
    setChosen(index);
    sheet.current!.showModal();
  };
  return (
    <section id="developers" aria-labelledby="developers-title" className="makers relative isolate overflow-clip text-white">
      <div className="relative">
        <div aria-hidden className="pointer-events-none absolute inset-0">
          <Cloud name="cloud-2" className="top-[4%] w-44 opacity-80 md:w-80" seconds={190} delay={-130} />
        </div>
        <div className="relative mx-auto grid max-w-2xl justify-items-center gap-4 px-5 pt-16 pb-20 text-center md:pt-24 md:pb-14">
          <h2 id="developers-title" className="makers-title font-pixel text-5xl leading-[.95] font-bold md:text-7xl">{t("Meet the developers")}</h2>
          <p className="text-xl leading-snug font-medium [text-shadow:0_1px_6px_#0b1a4d] md:text-2xl">
            {t("Two engineering students at {college} build LEVELUP together.", { college: COLLEGE })}
          </p>
          <p className="font-pixel text-xl leading-tight font-semibold text-[var(--lime)] [text-shadow:0_2px_0_#12240b]">{t("Tap a developer to open their profile.")}</p>
        </div>
        <div aria-hidden className="pointer-events-none absolute inset-0">
          <div className="makers-blossom absolute">
            <Island name="blossom-isle" drop={1.1} lazy />
            <Art name="pup" lazy className="pup" />
          </div>
          <div className="makers-castle absolute"><Island name="harry_potter" sizes="(min-width: 768px) 14vw, 104px" delay={-3} drop={1.1} lazy /></div>
        </div>
      </div>
      <div className="campsite">
        <Campfire />
        {DEVELOPERS.map((developer, index) => (
          <button key={developer.name} type="button" aria-haspopup="dialog" onClick={() => open(index)} style={{ left: SEATS[index].left, width: SEATS[index].width }} className="camper">
            <span aria-hidden className="camper-light" />
            <span className="camper-tag">
              <span className="text-lg font-semibold md:text-3xl">{developer.short}</span>
              <span className="text-sm md:text-lg">{t("Open profile")}</span>
            </span>
          </button>
        ))}
      </div>
      <Underside />
      <dialog
        ref={sheet}
        aria-label={DEVELOPERS[chosen].name}
        style={{ "--from": SEATS[chosen].from } as CSSProperties}
        onClick={(event) => event.target === event.currentTarget && sheet.current!.close()}
        className="maker-sheet"
      >
        <Profile {...DEVELOPERS[chosen]} onClose={() => sheet.current!.close()} />
      </dialog>
    </section>
  );
}

function Cloud({ name, className, seconds, delay }: { name: "cloud-2"; className: string; seconds: number; delay: number }) {
  return (
    <span className={`sail absolute ${className}`} style={{ animationDuration: `${seconds}s`, animationDelay: `${delay}s` }}>
      <Art name={name} sizes="30vw" lazy className="h-auto w-full" />
    </span>
  );
}

/** What hangs below the picture, while the evening turns into the night of the next section. */
function Underside() {
  return (
    <div aria-hidden className="underside pointer-events-none">
      {NIGHT.map(([left, top], i) => <i key={left} className="night-star" style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${-i * 0.7}s` }} />)}
      <Cloud name="cloud-2" className="top-[8%] w-40 opacity-60 md:w-96" seconds={170} delay={-150} />
      <Cloud name="cloud-2" className="top-[46%] w-28 opacity-35 md:w-64" seconds={210} delay={-60} />
      <div className="absolute top-[14%] right-[5%] w-[11%]"><Island name="islet-3" sizes="11vw" delay={-2} lazy /></div>
      <div className="absolute top-[52%] right-[21%] w-[7%]"><Island name="islet-4" sizes="7vw" delay={-5} lazy /></div>
      <div className="absolute top-[58%] left-[19%] w-[6%]"><Island name="islet-2" sizes="6vw" delay={-7} lazy /></div>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/developers/underside.webp" srcSet="/developers/underside-half.webp 805w, /developers/underside.webp 1610w" sizes="100vw" alt="" width={1610} height={640} loading="lazy" decoding="async" draggable={false} className="relative block h-auto w-full" />
      <Art name="spray" lazy className="underside-spray" />
    </div>
  );
}

/** Roshini's picture. The banner and the fire were cut out of it, so that they can move. */
function Campfire() {
  return (
    <div aria-hidden className="pointer-events-none">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/developers/camp.webp" srcSet="/developers/camp-half.webp 805w, /developers/camp.webp 1610w" sizes="100vw" alt="" width={1610} height={953} loading="lazy" decoding="async" draggable={false} className="campsite-picture" />
      <span className="waterfall" />
      {GLINTS.map(([left, top, delay]) => <i key={left} className="sea-glint" style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${delay}s` }} />)}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/developers/banner.webp" alt="" width={220} height={289} loading="lazy" decoding="async" draggable={false} className="camp-banner" />
      <span className="camp-light camp-lantern" style={{ left: "43.700%", top: "30%", width: "20%" }} />
      <span className="camp-light" style={{ left: "55.200%", top: "70%", width: "44%" }} />
      <span className="camp-flame"><Art name="flame" lazy /></span>
      {[-3, 2, -1, 4, 1, -2].map((way, i) => (
        <i key={way} className="camp-spark" style={{ "--way": way, animationDelay: `${-i * 0.47}s` } as CSSProperties} />
      ))}
      <Particles kind="blossom" count={14} />
      <Particles kind="fireflies" count={8} />
    </div>
  );
}

function Profile({ name, short, role, avatar, intro, education, motivation, contributions, technologies, interests, linkedin, github, onClose }: Developer & { onClose: () => void }) {
  return (
    <article className="maker">
      <span aria-hidden className="maker-edge" />
      {/* First in the card, so that it gets the focus and the card opens at its top. */}
      <button type="button" onClick={onClose} aria-label={t("Close")} className="maker-close">×</button>
      <div className="maker-face grid content-start gap-6 md:gap-4">
        <div className="grid items-center gap-5 md:grid-cols-[17rem_1fr] md:gap-8">
          <div className="maker-avatar">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={avatar} alt={t("Pixel-art portrait of {name}", { name })} width={840} height={828} loading="lazy" decoding="async" draggable={false} />
            <span aria-hidden className="maker-plate">{short}</span>
            {STARS.map(([left, top, delay]) => <i key={left} aria-hidden className="maker-star" style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${delay}s` }} />)}
          </div>
          <div lang="en" className="grid justify-items-start gap-3">
            <p className="maker-role px-4 pt-1.5 pb-2.5 font-pixel text-xl leading-none font-semibold">{role}</p>
            <h3 className="font-pixel text-4xl leading-none font-semibold">{name}</h3>
            {intro && <p className="text-lg leading-snug">{intro}</p>}
          </div>
        </div>
        <dl className="grid gap-5 md:gap-4">
          {(education || motivation) && (
            <div className="grid gap-5 md:grid-cols-2">
              {education && <Fact title={t("Education")}>{education.map((one) => <p key={one} className="mb-1.5">{one}</p>)}</Fact>}
              {motivation && <Fact title={t("Motivation")}>{motivation}</Fact>}
            </div>
          )}
          {contributions && <Fact title={t("Worked on")}><Tags all={contributions} /></Fact>}
          {technologies && <Fact title={t("Technologies")}><Tags all={technologies} tints={TINTS} /></Fact>}
          {interests && <Fact title={t("Interests")}><Tags all={interests} /></Fact>}
        </dl>
        <div className="mt-auto flex flex-wrap gap-4 pt-1 pb-2">
          {github && <Out href={github} name={name}>GitHub</Out>}
          {linkedin && <Out href={linkedin} name={name}>LinkedIn</Out>}
        </div>
      </div>
    </article>
  );
}

function Out({ href, name, children }: { href: string; name: string; children: string }) {
  return <a href={href} target="_blank" rel="noreferrer" aria-label={`${children}: ${name}`} className="maker-key">{children}</a>;
}

function Fact({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="grid content-start gap-2">
      <dt className="font-pixel text-xl leading-none font-semibold text-[var(--lime)]">{title}</dt>
      <dd lang="en" className="text-lg leading-snug">{children}</dd>
    </div>
  );
}

function Tags({ all, tints }: { all: string[]; tints?: Record<string, string> }) {
  return (
    <ul className="flex flex-wrap gap-2.5">
      {all.map((one) => (
        <li key={one} className="maker-tag">
          {tints && <i aria-hidden style={{ "--tint": tints[one] ?? "var(--lime)" } as CSSProperties} />}
          {one}
        </li>
      ))}
    </ul>
  );
}
