"use client";

import { useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";
import type { Slug } from "@/lib/api";
import { between, type Move, moveFor } from "./poses";

type Point = [x: number, y: number];

const SIZE = { torso: 78, upperArm: 41, foreArm: 40, thigh: 60, shin: 62 };
const FLOOR = 300;
const INK = "#1b1724";

const OUTFITS = {
  naruto: { top: "#2f4a8a", topDark: "#22366b", sleeve: "#2f4a8a", trim: "#d33f27", legs: "#33304a", shin: "#ead9b8", boots: "#1b1724", skin: "#d99a6c", hair: "#2a1d2b" },
  avengers: { top: "#eef3f5", topDark: "#c4d0d6", sleeve: "#4c5f6a", trim: "#ffb62e", legs: "#4c5f6a", shin: "#33434c", boots: "#ffb62e", skin: "#a96f4a", hair: "#15181c" },
  harry_potter: { top: "#8d2234", topDark: "#6d1526", sleeve: "#fbf6e9", trim: "#2f6b4c", legs: "#5a5f6b", shin: "#5a5f6b", boots: "#4a3020", skin: "#e8b48c", hair: "#5b3420" },
} satisfies Record<Slug, Record<string, string>>;

const reach = ([x, y]: Point, angle: number, length: number): Point => {
  const radians = (angle * Math.PI) / 180;
  return [x + Math.sin(radians) * length, y + Math.cos(radians) * length];
};

/** Works out where every joint is, then rests the lowest one on the floor. */
function joints(move: Move, t: number) {
  const pose = between(move, t);
  const front = move.view === "front";
  const across = pose.torso - 90;
  const neck = reach([0, 0], pose.torso, SIZE.torso);
  const limb = (side: number, i: number, root: Point, gap: number, angles: [number, number], lengths: [number, number]) => {
    const start = reach(root, across, side * gap);
    const middle = reach(start, angles[0], lengths[0]);
    return [start, middle, reach(middle, angles[1], lengths[1])] as [Point, Point, Point];
  };
  const thigh = SIZE.thigh * (pose.thigh ?? 1);
  // In front view limb 0 is on the left of the picture; in side view it is the far limb.
  const sides = [-1, 1];
  const arms = sides.map((side, i) =>
    limb(front ? side : 0, i, reach(neck, pose.torso, -8), 27, pose.arms[i], [SIZE.upperArm, SIZE.foreArm]));
  const legs = sides.map((side, i) =>
    limb(front ? side : 0, i, [0, 0], 12, pose.legs[i], [thigh, SIZE.shin]));
  const head = reach(neck, front ? mixHead(pose.torso) : pose.torso, 33);
  const lowest = Math.max(12, ...legs.flat().map(([, y]) => y), ...(front ? [] : arms.map((arm) => arm[2][1])), neck[1] + 6);
  return { front, pose, neck, arms, legs, head, drop: FLOOR - 12 - lowest };
}
const mixHead = (torso: number) => 180 + (torso - 180) * 1.3;

const line = (points: Point[]) => `M${points.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L")}`;

function Stroke({ points, width, color, outline = true }: { points: Point[]; width: number; color: string; outline?: boolean }) {
  return (
    <>
      {outline && <path d={line(points)} strokeWidth={width + 6} stroke={INK} />}
      <path d={line(points)} strokeWidth={width} stroke={color} />
    </>
  );
}

export function Figure({ slug, exercise, moving = true, className = "" }: {
  slug: Slug;
  exercise?: string;
  moving?: boolean;
  className?: string;
}) {
  const move = moveFor(exercise);
  const still = useReducedMotion();
  const [t, setT] = useState(0.5);

  useEffect(() => {
    if (!moving || still) return;
    let frame = 0;
    const tick = (now: number) => {
      setT((1 - Math.cos((now / 1000 / move.beat) * 2 * Math.PI)) / 2);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [moving, still, move]);

  const wear = OUTFITS[slug];
  const { front, pose, neck, arms, legs, head, drop } = joints(move, t);
  const lying = Math.abs(pose.torso - 180) > 45;

  const leg = ([hip, knee, foot]: Point[], i: number) => {
    const toe: Point = front ? [foot[0] + (i ? 7 : -7), foot[1] + 5] : reach(foot, pose.legs[i][1] + 80, 15);
    return (
      <g key={`leg${i}`}>
        <Stroke points={[foot, toe]} width={15} color={wear.boots} />
        <Stroke points={[hip, knee, foot]} width={23} color={wear.legs} />
        <Stroke points={[reach(knee, pose.legs[i][1], 26), foot]} width={18} color={wear.shin} outline={false} />
      </g>
    );
  };
  const arm = ([shoulder, elbow, hand]: Point[], i: number) => (
    <g key={`arm${i}`}>
      <Stroke points={[elbow, hand]} width={14} color={wear.skin} />
      <circle cx={hand[0]} cy={hand[1]} r="10" fill={wear.skin} stroke={INK} strokeWidth="3" />
      <Stroke points={[shoulder, elbow]} width={19} color={wear.sleeve} />
      <Stroke points={[elbow, reach(elbow, pose.arms[i][1], 9)]} width={16} color={wear.trim} outline={false} />
    </g>
  );

  const angle = 180 - pose.torso;
  return (
    <svg viewBox="-150 0 300 316" className={className} aria-hidden>
      <ellipse cx="0" cy={FLOOR} rx={lying ? 128 : 74} ry="9" fill={INK} opacity=".22" />
      {move.prop === "wall" && <path d={`M96 30h26v${FLOOR - 30}H96z`} fill="#fff" opacity=".75" stroke={INK} strokeWidth="3" />}
      {move.prop === "stool" && <path d={front ? "M-34 214h68v14h-68zM-26 228l-6 70M26 228l6 70" : "M-30 230h52v13h-52zM-24 243l-4 56M16 243l4 56"} fill="#a9774a" stroke={INK} strokeWidth="6" />}
      <g transform={`translate(${lying ? (pose.torso > 180 ? 20 : -20) : 0} ${drop})`} fill="none" strokeLinecap="round" strokeLinejoin="round">
        {!front && arm(arms[0], 0)}
        {front ? legs.map(leg) : leg(legs[0], 0)}
        {!front && leg(legs[1], 1)}
        <Torso slug={slug} front={front} angle={angle} />
        {front ? arms.map(arm) : arm(arms[1], 1)}
        <g transform={`translate(${head[0]} ${head[1]}) rotate(${front ? angle * 1.3 : angle})`}>
          <Head slug={slug} front={front} />
        </g>
      </g>
    </svg>
  );
}

/** Drawn upright from the hips at the origin, then turned with the body. */
function Torso({ slug, front, angle }: { slug: Slug; front: boolean; angle: number }) {
  const wear = OUTFITS[slug];
  const shape = front
    ? "M-17 8L-20-26-31-66q2-14 15-15h32q13 1 15 15L20-26 17 8q-17 8-34 0z"
    : "M-16 6Q-20-34-17-68q4-14 17-14t18 14Q20-34 15 6 0 14-16 6z";
  return (
    <g transform={`rotate(${angle})`}>
      <path d="M0-92v14" stroke={INK} strokeWidth="19" /><path d="M0-94v18" stroke={wear.skin} strokeWidth="13" />
      <path d={shape} fill={wear.top} stroke={INK} strokeWidth="6" />
      <path d={shape} fill={wear.top} />
      {slug === "naruto" && (
        <>
          {front && <path d="M-12-81L4-28 18-81M4-28l-2 26" stroke={wear.topDark} strokeWidth="5" />}
          <path d={front ? "M-19-14h38" : "M-17-14h33"} stroke={wear.trim} strokeWidth="13" />
          <path d="M-14-84q14 12 28 0" stroke={INK} strokeWidth="19" /><path d="M-14-84q14 12 28 0" stroke={wear.trim} strokeWidth="13" />
          <path d="M-15-82l-24 14 3 14" stroke={INK} strokeWidth="13" /><path d="M-15-82l-24 14 3 14" stroke={wear.trim} strokeWidth="8" />
        </>
      )}
      {slug === "avengers" && (
        <>
          <path d={front ? "M-28-58l20 14h16l20-14" : "M-16-54l32 8"} stroke={wear.trim} strokeWidth="6" />
          <path d={front ? "M-19-20h38" : "M-17-20h33"} stroke={wear.topDark} strokeWidth="5" />
          <path d={front ? "M-18-4h36" : "M-15-4h30"} stroke="#33434c" strokeWidth="9" />
          {front && <circle cy="-40" r="6" fill={wear.trim} />}
        </>
      )}
      {slug === "harry_potter" && (
        <>
          {front && <><path d="M-11-82L0-46l11-36z" fill="#fbf6e9" /><path d="M0-46V4" stroke={wear.topDark} strokeWidth="3" /></>}
          {front && [-34, -20, -6].map((y) => <circle key={y} cx="5" cy={y} r="2" fill="#f4c14f" />)}
          <path d="M-15-84q15 13 30 0" stroke={INK} strokeWidth="20" /><path d="M-15-84q15 13 30 0" stroke={wear.trim} strokeWidth="14" />
          <path d="M10-78l4 34" stroke={INK} strokeWidth="17" /><path d="M10-78l4 34" stroke={wear.trim} strokeWidth="11" />
        </>
      )}
    </g>
  );
}

function Head({ slug, front }: { slug: Slug; front: boolean }) {
  const { skin, hair, trim } = OUTFITS[slug];
  return (
    <>
      {slug === "naruto" && <path d={front ? "M-10-27q-8-18 8-22 4-10 16-6-4 8 2 12-2 12-14 16z" : "M-20-20q-18-10-14-26 12 2 14 8 6-6 14-4-2 14-8 22z"} fill={hair} stroke={INK} strokeWidth="4" />}
      {slug === "harry_potter" && <path d="M-32-6q-10-14 2-20-2-14 12-14 8-10 20-4 14-4 18 8 12 4 8 16 8 10-2 18z" fill={hair} stroke={INK} strokeWidth="5" />}
      <path d={front ? "M-27-6q0-26 27-26t27 26v8Q24 24 0 30-24 24-27 2z" : "M-25-4q0-27 26-27 24 0 25 24l5 9-5 3v7q0 14-14 15-12 2-22-4-15-8-15-27z"} fill={skin} stroke={INK} strokeWidth="5" />
      {front ? (
        <>
          <path d="M-17-5q6-5 12-1M17-5q-6-5-12-1" stroke={INK} strokeWidth="3.500" />
          <ellipse cx="-11" cy="4" rx="3.400" ry="4.600" fill={INK} /><ellipse cx="11" cy="4" rx="3.400" ry="4.600" fill={INK} />
          <circle cx="-10" cy="2.500" r="1.200" fill="#fff" /><circle cx="12" cy="2.500" r="1.200" fill="#fff" />
          <path d="M-6 17q6 4 12 0" stroke={INK} strokeWidth="3" />
        </>
      ) : (
        <>
          <path d="M9-6q6-4 11 0" stroke={INK} strokeWidth="3.500" /><ellipse cx="15" cy="3" rx="3" ry="4.500" fill={INK} />
          <path d="M14 16h8" stroke={INK} strokeWidth="3" />
          <path d="M-8 2q-7-3-6 4 2 6 7 4" stroke={INK} strokeWidth="3" />
        </>
      )}
      {slug === "naruto" && <path d={front ? "M-29-4q-4-30 29-30T29-4l-9-12-6 7-8-10-6 9-8-9-7 10-7-6z" : "M-27 6q-6-42 28-40 24 0 24 24l-10-6-4 8-8-10-6 12-6-4-6 14z"} fill={hair} stroke={INK} strokeWidth="4" />}
      {slug === "avengers" && (
        <>
          <path d={front ? "M-28-6q-4-32 30-31 28 0 26 31-4-12-10-15-20 6-38-2-6 6-8 17z" : "M-27 4q-6-42 30-40 24 2 22 24-14 0-24-8-6 14-14 14-8 0-8 10z"} fill={hair} stroke={INK} strokeWidth="4" />
          <path d={front ? "M-28 0v12M28 0v12" : "M-10 0v11"} stroke={trim} strokeWidth="6" />
        </>
      )}
      {slug === "harry_potter" && <path d={front ? "M-28-2q-6-26 14-28 14-8 28 0 18 4 14 28-4-14-12-16-8 6-16 0-8 6-16 2-8 4-12 14z" : "M-28 10q-8-38 24-42 26-2 28 20-10 2-14-4-6 8-14 4-2 10-10 8-2 12-14 14z"} fill={hair} stroke={INK} strokeWidth="4" />}
    </>
  );
}
