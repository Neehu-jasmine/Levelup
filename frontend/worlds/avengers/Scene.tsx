const TOWERS = [[40, 250, 60], [110, 190, 44], [164, 280, 70], [244, 150, 50], [304, 240, 66], [430, 210, 54], [494, 130, 46], [548, 260, 74], [632, 180, 52], [694, 230, 70]];

/** The command room, looking out over a city at night. */
export function CommandScene({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 800 600" preserveAspectRatio="xMidYMax slice" className={className} aria-hidden>
      <path d="M0 0h800v600H0z" fill="#1c2a33" />
      <path d="M0 200h800v200H0z" fill="#2b3f4a" />
      <g fill="#131d23">
        {TOWERS.map(([x, y, w]) => <path key={x} d={`M${x} ${y}h${w}v${400 - y}h-${w}z`} />)}
      </g>
      <g fill="#ffb62e">
        {TOWERS.flatMap(([x, y, w], i) =>
          [0, 1, 2, 3].map((n) => (
            <path key={`${x}-${n}`} d={`M${x + 8 + ((i * 13 + n * 17) % (w - 20))} ${y + 14 + n * 30}h6v9h-6z`} opacity={0.4 + ((i + n) % 3) * 0.3} />
          )),
        )}
      </g>
      <path d="M0 0h800v90L700 60H100L0 90zM386 60h28v350h-28zM0 390h800v210H0z" fill="#0f161b" />
      <path d="M0 0l60 60v330L0 420zM800 0l-60 60v330l60 30z" fill="#0f161b" />
      <path d="M230 600l70-130h200l70 130z" fill="#1a242b" />
      <ellipse cx="400" cy="470" rx="230" ry="48" fill="#24333c" />
      <g fill="none" stroke="#dce7ec">
        <ellipse cx="400" cy="462" rx="190" ry="36" strokeWidth="2" opacity=".5" />
        <ellipse cx="400" cy="462" rx="120" ry="22" strokeWidth="2" opacity=".7" />
        <path d="M210 462h380M400 426v72" opacity=".3" />
      </g>
      <path d="M400 462l0-120 70 26-70 24z" fill="#ffb62e" />
      <ellipse cx="400" cy="462" rx="12" ry="4" fill="#ffb62e" />
      <g fill="#34444e"><path d="M120 440h90v70h-90zM590 440h90v70h-90z" /></g>
      <g stroke="#ffb62e" strokeWidth="4"><path d="M134 458h40M134 474h60M604 458h56M604 474h34" /></g>
    </svg>
  );
}
