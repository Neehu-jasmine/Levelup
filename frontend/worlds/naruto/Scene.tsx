const LEAVES = [[250, 60, 0], [420, 20, -4], [640, 90, -8], [760, 40, -2], [540, 10, -6]];

/** The training ground at dusk. */
export function VillageScene({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 800 600" preserveAspectRatio="xMidYMax slice" className={className} aria-hidden>
      <defs>
        <linearGradient id="dusk" x2="0" y2="1">
          <stop offset="0" stopColor="#8f3f55" /><stop offset=".45" stopColor="#e4713a" /><stop offset=".8" stopColor="#f6b765" />
        </linearGradient>
      </defs>
      <path d="M0 0h800v600H0z" fill="url(#dusk)" />
      <circle cx="540" cy="250" r="92" fill="#fbe0a4" />
      <path d="M0 330l120-80 90 60 130-120 140 140 90-60 230 90v240H0z" fill="#a94a4c" />
      <path d="M0 400l170-70 130 60 150-50 160 60 190-50v250H0z" fill="#6c3350" />
      <g fill="#2a2140">
        <path d="M0 470c120-30 260-34 400-30s290 0 400-20v180H0z" />
        <path d="M112 250h14v220h-14zM274 250h14v220h-14zM100 282h200v13H100z" />
        <path d="M78 236c60 14 184 14 244 0l6 20c-70 14-186 14-256 0z" />
        <path d="M182 256h36v26h-36z" />
        <path d="M640 360h12v100h-12zM616 384h60v9h-60zM622 414h48v9h-48zM700 372h12v90h-12zM678 394h56v9h-56z" />
        <path d="M0 160c30 0 60 30 50 60 24 4 34 40 12 58 14 26-4 44-26 42v150H14V320H0z" />
      </g>
      <circle cx="152" cy="316" r="13" fill="#f6b765" /><circle cx="248" cy="316" r="13" fill="#f6b765" />
      <path d="M0 520c200-26 480-22 800-34v114H0z" fill="#1d1a26" />
      <g fill="#f7c67c">
        {LEAVES.map(([x, y, delay]) => (
          <path key={x} className="leaf" style={{ animationDelay: `${delay}s` }} d={`M${x} ${y}q9-9 18 0-9 9-18 0z`} />
        ))}
      </g>
    </svg>
  );
}
