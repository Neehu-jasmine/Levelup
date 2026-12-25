import sizes from "./art.json";

export type ArtName = keyof typeof sizes;

/** A pixel picture from public/art, which art/build.py draws. */
export function Art({ name, alt = "", className = "" }: { name: ArtName; alt?: string; className?: string }) {
  const [width, height] = sizes[name];
  // The pictures are small and must stay sharp, so Next's image resizing would only hurt.
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/art/${name}.png`} width={width} height={height} alt={alt} draggable={false} className={`pixel ${className}`} />;
}
