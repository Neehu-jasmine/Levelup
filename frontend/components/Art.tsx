const SIZES = {
  naruto: [194, 273],
  avengers: [190, 386],
  harry_potter: [206, 381],
  rooftop: [344, 446],
  goro: [130, 191],
  vanta: [140, 135],
  quill: [114, 211],
  logo: [170, 56],
  "cloud-1": [168, 54],
  "cloud-2": [126, 52],
  "cloud-3": [188, 59],
} as const;
export type ArtName = keyof typeof SIZES;

/** A pixel picture from public/art, which art/build.py draws. */
export function Art({ name, alt = "", className = "" }: { name: ArtName; alt?: string; className?: string }) {
  const [width, height] = SIZES[name];
  // The pictures are small and must stay sharp, so Next's image resizing would only hurt.
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/art/${name}.png`} width={width} height={height} alt={alt} draggable={false} className={`pixel ${className}`} />;
}
