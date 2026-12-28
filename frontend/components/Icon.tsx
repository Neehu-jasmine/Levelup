const PATHS = {
  home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  journey: "M5 21V4M5 5h13l-3 4 3 4H5",
  train: "M3 9v6M6.500 6v12M17.500 6v12M21 9v6M6.500 12h11",
  mentor: "M12 3a3.500 3.500 0 0 1 3.500 3.500v5a3.500 3.500 0 0 1-7 0v-5A3.500 3.500 0 0 1 12 3zM5 11a7 7 0 0 0 14 0M12 18v3",
  you: "M8.500 4h7v7h-7zM5 20v-5h14v5",
  trophy: "M7 4h10v5a5 5 0 0 1-10 0zM7 6H4v2l3 2M17 6h3v2l-3 2M12 14v4M8 20h8",
  target: "M12 3v4M12 17v4M3 12h4M17 12h4M8 8h8v8H8z",
  chart: "M4 20V4M4 20h16M9 16v-5M13 16V7M17 16v-7",
  calendar: "M4 6h16v14H4zM4 10.500h16M8 3v4M16 3v4",
  settings: "M4 7h9M17 7h3M13 5v4M4 17h3M11 17h9M7 15v4",
  play: "M7 4l13 8-13 8z",
  pause: "M8 5v14M16 5v14",
  next: "M5 5l10 7-10 7zM19 5v14",
  back: "M19 5L9 12l10 7zM5 5v14",
  left: "M20 12H5M11 5l-7 7 7 7",
  sound: "M4 9v6h4l5 4V5L8 9zM16.500 9a4 4 0 0 1 0 6M19 6.500a8 8 0 0 1 0 11",
  muted: "M4 9v6h4l5 4V5L8 9zM17 9.500l5 5M22 9.500l-5 5",
  music: "M9 18V5l11-2v13M9 18a3 3 0 1 1-3-3h3M20 16a3 3 0 1 1-3-3h3",
  camera: "M4 8h4l2-3h4l2 3h4v11H4zM12 10.500a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
  pen: "M4 20l1-5L16 4l4 4L9 19z",
  steps: "M4 5v9l-1 1v4h18v-3l-8-4-3-7-2 2zM3 16h10",
  moon: "M14 4a8.500 8.500 0 1 0 6 12.500A8 8 0 0 1 14 4zM18 4v4M16 6h4",
  save: "M12 3l8 3v6c0 5-3.500 7.500-8 9-4.500-1.500-8-4-8-9V6zM8.500 12l2.500 2.500 4.500-5",
  phone: "M5 4h4l2 5-3 2a12 12 0 0 0 5 5l2-3 5 2v4h-2A14 14 0 0 1 5 6z",
  hang_up: "M3 14v-3c5-4 13-4 18 0v3h-5v-3h-8v3z",
  mic_off: "M9 9v3a3 3 0 0 0 5 2.200M15 11V6a3 3 0 0 0-6-1M5 11a7 7 0 0 0 11 5.700M19 11v2M12 18v3M4 4l16 16",
  check: "M4 12l5 5L20 6",
  water: "M12 3l6 8v4a6 6 0 0 1-12 0v-4zM9 15a3 3 0 0 0 3 3",
  stretch: "M12 3v2M4 7l8 3 8-3M12 10v5M12 15l-5 6M12 15l5 6",
  calm: "M12 4v4M5 8l2.500 2.500M19 8l-2.500 2.500M3 18h18M7 18a5 5 0 0 1 10 0",
  download: "M12 3v12M6 10l6 6 6-6M4 20h16",
  share: "M12 16V3M7 8l5-5 5 5M5 12v8h14v-8",
  copy: "M8 8h12v12H8zM16 8V4H4v12h4",
  lock: "M5 11h14v9H5zM8 11V8a4 4 0 0 1 8 0v3M12 14v3",
  send: "M5 12h14M13 6l6 6-6 6",
};
export type IconName = keyof typeof PATHS;

export function Icon({ name, className = "size-6" }: { name: IconName; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="square" strokeLinejoin="miter" aria-hidden>
      <path d={PATHS[name]} />
    </svg>
  );
}
