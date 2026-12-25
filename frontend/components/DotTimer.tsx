import type { Slug } from "@/lib/api";

const GLYPHS: Record<string, string> = {
  G: "01110 10001 10000 10111 10001 10001 01110",
  Y: "10001 10001 01010 00100 00100 00100 00100",
  M: "10001 11011 10101 10101 10001 10001 10001",
  "0": "01110 10001 10001 10001 10001 10001 01110",
  "1": "00100 01100 00100 00100 00100 00100 01110",
  "2": "01110 10001 00001 00110 01000 10000 11111",
  "3": "01110 10001 00001 00110 00001 10001 01110",
  "4": "00010 00110 01010 10010 11111 00010 00010",
  "5": "11111 10000 11110 00001 00001 10001 01110",
  "6": "01110 10000 10000 11110 10001 10001 01110",
  "7": "11111 00001 00010 00100 00100 01000 01000",
  "8": "01110 10001 10001 01110 10001 10001 01110",
  "9": "01110 10001 10001 01111 00001 00001 01110",
  ":": "0 0 1 0 1 0 0",
};

const two = (n: number) => String(n).padStart(2, "0");

export function DotTimer({ seconds, ...rest }: { seconds: number; slug: Slug; className: string }) {
  return <DotNumber text={`${two(Math.floor(seconds / 60))}:${two(seconds % 60)}`} role="timer" {...rest} />;
}

/** Numbers made of dots: ink spots, lit squares or little stars, depending on the universe. */
export function DotNumber({ text, slug, className, role = "img" }: { text: string; slug: Slug; className: string; role?: string }) {
  let x = 0;
  const dots = [...text].flatMap((character) => {
    const rows = GLYPHS[character].split(" ");
    const start = x;
    x += rows[0].length + 1;
    return rows.flatMap((row, y) => [...row].flatMap((on, i) => (on === "1" ? [[start + i, y]] : [])));
  });
  return (
    <svg viewBox={`-.5 -.5 ${x - 1} 7`} className={className} fill="currentColor" role={role} aria-label={text}>
      {dots.map(([cx, cy]) =>
        slug === "avengers" ? <rect key={`${cx} ${cy}`} x={cx - 0.36} y={cy - 0.36} width=".72" height=".72" />
        : slug === "harry_potter" ? <path key={`${cx} ${cy}`} d={`M${cx} ${cy - 0.5}L${cx + 0.16} ${cy - 0.16} ${cx + 0.5} ${cy} ${cx + 0.16} ${cy + 0.16} ${cx} ${cy + 0.5} ${cx - 0.16} ${cy + 0.16} ${cx - 0.5} ${cy} ${cx - 0.16} ${cy - 0.16}z`} />
        : <circle key={`${cx} ${cy}`} cx={cx} cy={cy} r=".4" />,
      )}
    </svg>
  );
}
