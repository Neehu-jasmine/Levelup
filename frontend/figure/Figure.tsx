"use client";

import { useReducedMotion } from "motion/react";
import { useEffect, useRef } from "react";
import type { Slug } from "@/lib/api";
import { moveFor } from "./poses";
import { HEIGHT, sprite, WIDTH } from "./sprite";

const FRAMES_PER_SECOND = 14; // few enough to look like a drawn sprite

/** A universe's fighter, doing an exercise or standing ready when none is named. */
export function Figure({ slug, exercise, moving = true, className = "" }: {
  slug: Slug;
  exercise?: string;
  moving?: boolean;
  className?: string;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const still = useReducedMotion();

  useEffect(() => {
    const context = canvas.current!.getContext("2d")!;
    const picture = context.createImageData(WIDTH, HEIGHT);
    const pixels = new Uint32Array(picture.data.buffer);
    const move = moveFor(exercise);
    const draw = (t: number, clock: number) => {
      pixels.set(sprite(slug, move, t, clock));
      context.putImageData(picture, 0, 0);
    };
    if (!moving || still) return draw(0.5, 1);

    let frame = 0;
    let last = -1;
    const tick = (now: number) => {
      const count = Math.floor((now / 1000) * FRAMES_PER_SECOND);
      if (count !== last) {
        last = count;
        const clock = count / FRAMES_PER_SECOND;
        draw((1 - Math.cos((clock / move.beat) * 2 * Math.PI)) / 2, clock);
      }
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [slug, exercise, moving, still]);

  return <canvas ref={canvas} width={WIDTH} height={HEIGHT} aria-hidden className={`object-contain [image-rendering:pixelated] ${className}`} />;
}
