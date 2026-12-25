const PATHS = {
  home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  journey: "M5 21V4M5 5h13l-3 4 3 4H5",
  train: "M3 9v6M6.500 6v12M17.500 6v12M21 9v6M6.500 12h11",
  mentor: "M12 3a3.500 3.500 0 0 1 3.500 3.500v5a3.500 3.500 0 0 1-7 0v-5A3.500 3.500 0 0 1 12 3zM5 11a7 7 0 0 0 14 0M12 18v3",
  play: "M7 4l13 8-13 8z",
  pause: "M8 5v14M16 5v14",
  next: "M5 5l10 7-10 7zM19 5v14",
  back: "M19 5L9 12l10 7zM5 5v14",
  sound: "M4 9v6h4l5 4V5L8 9zM16.500 9a4 4 0 0 1 0 6M19 6.500a8 8 0 0 1 0 11",
  muted: "M4 9v6h4l5 4V5L8 9zM17 9.500l5 5M22 9.500l-5 5",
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
