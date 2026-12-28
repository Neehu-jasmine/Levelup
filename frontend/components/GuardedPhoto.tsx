"use client";

import { useEffect, useRef, useState } from "react";

const WIDTH = 480;
const HEIGHT = 600;

/**
 * A photo that is hard to take away. It is painted, so there is no picture to drag, save or open,
 * and it blurs while another window is in front, as with most screenshot tools on a computer.
 * No website can stop a phone's own screenshot, so never promise that anywhere.
 */
export function GuardedPhoto({ src, alt }: { src: string; alt: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [away, setAway] = useState(false);

  useEffect(() => {
    let current = true;
    const photo = new Image();
    photo.onload = () => {
      const pen = canvas.current?.getContext("2d");
      if (!current || !pen) return;
      const scale = Math.max(WIDTH / photo.width, HEIGHT / photo.height);
      const [width, height] = [photo.width * scale, photo.height * scale];
      pen.drawImage(photo, (WIDTH - width) / 2, (HEIGHT - height) / 2, width, height);
    };
    photo.src = src;
    return () => { current = false; };
  }, [src]);

  useEffect(() => {
    const hide = () => setAway(true);
    const show = () => setAway(false);
    window.addEventListener("blur", hide);
    window.addEventListener("focus", show);
    return () => {
      window.removeEventListener("blur", hide);
      window.removeEventListener("focus", show);
    };
  }, []);

  return (
    <div onContextMenu={(event) => event.preventDefault()} className="guarded absolute inset-0">
      <canvas ref={canvas} width={WIDTH} height={HEIGHT} role="img" aria-label={alt} className={`size-full object-cover ${away ? "blur-xl" : ""}`} />
    </div>
  );
}
