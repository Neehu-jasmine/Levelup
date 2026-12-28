/** Small things in the air. They fall or rise on their own, with no script running. */
export const KINDS = {
  petals: { colors: ["#ff8a5c", "#ff6a4a", "#ffb48a"], motion: "fall-drift" },
  blossom: { colors: ["#ffb3dc", "#ff8fc8", "#ffe1f0"], motion: "fall-drift" },
  fireflies: { colors: ["#d9ff6b", "#fff7a8", "#a8f06a"], motion: "rise-drift" },
  embers: { colors: ["#ff7a2f", "#ffb347", "#ff4d2e"], motion: "rise-drift" },
  leaves: { colors: ["#ffb347", "#f26a35", "#cf3b34"], motion: "fall-drift" },
  sparks: { colors: ["#7fdcff", "#d6f6ff", "#38b6ff"], motion: "rise-drift" },
  motes: { colors: ["#ffe08a", "#fff3c4", "#c9b0ff"], motion: "rise-drift" },
};

export function Particles({ kind, count = 16 }: { kind: keyof typeof KINDS; count?: number }) {
  const { colors, motion } = KINDS[kind];
  const glows = motion === "rise-drift";
  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
      {Array.from({ length: count }, (_, i) => {
        const size = 4 + ((i * 7) % 5) * 1.5;
        const color = colors[i % colors.length];
        return (
          <span
            key={i}
            className={`absolute ${motion}`}
            style={{
              left: `${(i * 61.8 + 7) % 100}%`,
              width: size,
              height: size,
              background: color,
              boxShadow: glows ? `0 0 ${size * 2}px ${color}` : undefined,
              animationDuration: `${11 + ((i * 5) % 9)}s`,
              animationDelay: `${-((i * 3.7) % 20)}s`,
            }}
          />
        );
      })}
    </div>
  );
}
