import art from "./art.json";

export type ArtName = keyof typeof art;
type Picture = { size: number[]; half: boolean; falls?: number[][] };

export const picture = (name: ArtName): Picture => art[name];

/** A rendered picture from public/art, which art/build.py draws. `sizes` says how wide it is shown. */
export function Art({ name, alt = "", className = "", sizes, lazy = false }: {
  name: ArtName;
  alt?: string;
  className?: string;
  sizes?: string;
  lazy?: boolean;
}) {
  const { size: [width, height], half } = picture(name);
  return (
    // The site is a static export, so the smaller copies are made by art/build.py.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={`/art/${name}.webp`}
      srcSet={half ? `/art/${name}-half.webp ${Math.floor(width / 2)}w, /art/${name}.webp ${width}w` : undefined}
      sizes={half ? sizes : undefined}
      width={width}
      height={height}
      alt={alt}
      loading={lazy ? "lazy" : "eager"}
      decoding="async"
      draggable={false}
      className={className}
    />
  );
}
