function Candle({ x, y, height }: { x: number; y: number; height: number }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle cy="-16" r="46" fill="#f4c14f" opacity=".14" />
      <path className="flame" d="M0-34c10 14 9 28 0 30-9-2-10-16 0-30z" fill="#f4c14f" />
      <path d={`M-9 0h18v${height}h-18z`} fill="#f1e7cf" />
      <path d="M-9 0h18v9c-3 6-6 2-8 0-3 6-7 4-10 0z" fill="#fffaf0" />
    </g>
  );
}

const BOOKS = [[60, 34, 120, "#8d2234"], [98, 26, 100, "#c69a45"], [128, 40, 132, "#31523f"], [172, 24, 92, "#5a4634"], [596, 30, 112, "#31523f"], [630, 38, 128, "#8d2234"], [672, 24, 96, "#c69a45"], [700, 36, 118, "#44566b"]] as const;

/** A castle study by candlelight. */
export function StudyScene({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 800 600" preserveAspectRatio="xMidYMax slice" className={className} aria-hidden>
      <path d="M0 0h800v600H0z" fill="#17211c" />
      <g stroke="#22302a" strokeWidth="3" fill="none">
        <path d="M0 90h800M0 180h800M0 270h800M0 360h800M90 0v90M240 0v90M560 0v90M710 0v90M40 90v90M180 90v90M620 90v90M760 90v90M90 180v90M710 180v90M40 270v90M180 270v90M620 270v90M760 270v90" />
      </g>
      <path d="M270 440V210c0-90 60-150 130-180 70 30 130 90 130 180v230z" fill="#5a4634" />
      <path d="M288 424V212c0-78 50-130 112-160 62 30 112 82 112 160v212z" fill="#24405a" />
      <circle cx="446" cy="160" r="34" fill="#f1e7cf" /><circle cx="460" cy="150" r="30" fill="#24405a" />
      <path d="M288 424v-70l30-24 26 20v-50l18-26 18 26v44l34-18 36 26v-60l16-22 16 22v58l30 20v54z" fill="#122230" />
      <path d="M322 372h7v11h-7zM358 316h7v11h-7zM462 312h7v11h-7z" fill="#f4c14f" />
      <path d="M396 52h8v372h-8zM288 236h224v8H288z" fill="#5a4634" />
      {BOOKS.map(([x, w, h, color]) => (
        <g key={x}>
          <path d={`M${x} ${470 - h}h${w}v${h}h-${w}z`} fill={color} />
          <path d={`M${x} ${486 - h}h${w}M${x} ${452}h${w}`} stroke="#ecdfbd" strokeWidth="2" opacity=".5" />
        </g>
      ))}
      <path d="M0 470h800v130H0z" fill="#4a3320" /><path d="M0 470h800v12H0z" fill="#6b4a2c" />
      <Candle x={244} y={400} height={72} /><Candle x={560} y={416} height={56} />
      <Candle x={120} y={196} height={34} /><Candle x={690} y={150} height={34} />
      <g transform="translate(400 470)">
        <path d="M-26 0c-8-40 2-66 26-66s34 26 26 66z" fill="#c9b48a" />
        <path d="M-24-52l6-20 14 12h8l14-12 6 20z" fill="#a88f62" />
        <circle cx="-9" cy="-46" r="9" fill="#fffaf0" /><circle cx="9" cy="-46" r="9" fill="#fffaf0" />
        <circle cx="-8" cy="-46" r="4" fill="#33271a" /><circle cx="8" cy="-46" r="4" fill="#33271a" />
        <path d="M0-42l5 9H-5z" fill="#e4713a" />
      </g>
    </svg>
  );
}
