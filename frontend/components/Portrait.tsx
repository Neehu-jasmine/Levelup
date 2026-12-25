import type { Slug } from "@/lib/api";

/** Original mentor portraits. The mouth moves while the mentor speaks. */
export function Portrait({ slug, talking = false, className = "" }: {
  slug: Slug;
  talking?: boolean;
  className?: string;
}) {
  const mouth = talking ? "mouth-talking" : undefined;
  return (
    <svg viewBox="0 0 120 120" className={className} aria-hidden>
      {slug === "naruto" && (
        <>
          <circle cx="60" cy="60" r="60" fill="#c8371f" />
          <path d="M12 120c4-24 22-34 48-34s44 10 48 34z" fill="#2a2140" />
          <path d="M44 86l16 16 16-16v-12H44z" fill="#a9683f" />
          <path d="M34 46c0-20 12-28 26-28s26 8 26 28v14c0 18-12 28-26 28S34 78 34 60z" fill="#c4814f" />
          <path d="M34 62c2 20 12 27 26 27s24-7 26-27c-4 6-10 8-26 8s-22-2-26-8z" fill="#3a2a33" />
          <path d="M28 46c-2-24 14-36 32-36s34 12 32 36l-7-10-8 6-8-9-9 8-9-8-8 9-8-6z" fill="#221a2c" />
          <path d="M40 47l15 5M80 47l-15 5" stroke="#221a2c" strokeWidth="5" strokeLinecap="round" />
          <circle cx="48" cy="57" r="2.600" fill="#221a2c" /><circle cx="72" cy="57" r="2.600" fill="#221a2c" />
          <path d="M77 50l6 17" stroke="#8a4a35" strokeWidth="2.500" strokeLinecap="round" />
          <rect className={mouth} x="51" y="74" width="18" height="6" rx="3" fill="#f7e8c9" />
        </>
      )}
      {slug === "avengers" && (
        <>
          <circle cx="60" cy="60" r="60" fill="#1a242b" />
          <circle cx="60" cy="60" r="44" fill="none" stroke="#34444e" strokeWidth="10" />
          <path d="M60 16a44 44 0 0 1 38 22M22 82a44 44 0 0 1-4-34" fill="none" stroke="#ffb62e" strokeWidth="4" />
          <path d="M18 60c14-22 28-28 42-28s28 6 42 28c-14 22-28 28-42 28S32 82 18 60z" fill="#dce7ec" />
          <circle cx="60" cy="60" r="20" fill="#0f161b" />
          <circle className={mouth} cx="60" cy="60" r="11" fill="#ffb62e" />
          <circle cx="66" cy="53" r="3" fill="#dce7ec" />
        </>
      )}
      {slug === "harry_potter" && (
        <>
          <circle cx="60" cy="60" r="60" fill="#31523f" />
          <path d="M14 120c4-22 20-32 46-32s42 10 46 32z" fill="#8d2234" />
          <path d="M50 84h20v10l-10 9-10-9z" fill="#d9a279" />
          <circle cx="60" cy="16" r="12" fill="#8b8f96" />
          <path d="M34 54c-2-22 10-32 26-32s28 10 26 32z" fill="#8b8f96" />
          <path d="M38 50c4-12 12-16 22-16s18 4 22 16v12c0 16-10 26-22 26S38 78 38 62z" fill="#ecb990" />
          <circle cx="49" cy="58" r="9" fill="#f7f1df" stroke="#33271a" strokeWidth="3" />
          <circle cx="71" cy="58" r="9" fill="#f7f1df" stroke="#33271a" strokeWidth="3" />
          <path d="M58 58h4M41 43l12 3M79 43l-12 3" stroke="#33271a" strokeWidth="3" strokeLinecap="round" />
          <circle cx="50" cy="59" r="3" fill="#33271a" /><circle cx="70" cy="59" r="3" fill="#33271a" />
          <ellipse className={mouth} cx="60" cy="77" rx="6" ry="4.500" fill="#8d2234" />
          <path d="M72 14L98 2 88 26z" fill="#ecdfbd" /><path d="M68 20L98 2" stroke="#33271a" strokeWidth="2" />
        </>
      )}
    </svg>
  );
}
