import { Art, type ArtName, picture } from "@/components/Art";

/** A floating island whose water keeps falling. `drop` is how far below the picture's top the sea lies, in its own heights. */
export function Island({ name, sizes, drop = 1.1, delay = 0, lazy = false }: {
  name: ArtName;
  sizes?: string;
  drop?: number;
  delay?: number;
  lazy?: boolean;
}) {
  const { falls = [] } = picture(name);
  return (
    <span className="hover-island relative block w-full" style={{ animationDelay: `${delay}s` }}>
      <Art name={name} sizes={sizes} lazy={lazy} className="block h-auto w-full" />
      {falls.map(([x, y]) => (
        <span
          key={x}
          aria-hidden
          className="waterfall -translate-x-1/2"
          style={{ left: `${x}%`, top: `${y}%`, height: `${drop * 100 - y}%` }}
        />
      ))}
    </span>
  );
}
