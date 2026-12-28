import { currentLanguage, locale } from "./text";

/** Chrome has no Odia or Punjabi dates, so their names are written out here. Days start on Sunday. */
const NAMES: Record<string, { days: string[]; short: string[]; months: string[] }> = {
  odia: {
    days: ["ରବିବାର", "ସୋମବାର", "ମଙ୍ଗଳବାର", "ବୁଧବାର", "ଗୁରୁବାର", "ଶୁକ୍ରବାର", "ଶନିବାର"],
    short: ["ରବି", "ସୋମ", "ମଙ୍ଗଳ", "ବୁଧ", "ଗୁରୁ", "ଶୁକ୍ର", "ଶନି"],
    months: ["ଜାନୁଆରୀ", "ଫେବୃଆରୀ", "ମାର୍ଚ୍ଚ", "ଅପ୍ରେଲ", "ମଇ", "ଜୁନ", "ଜୁଲାଇ", "ଅଗଷ୍ଟ", "ସେପ୍ଟେମ୍ବର", "ଅକ୍ଟୋବର", "ନଭେମ୍ବର", "ଡିସେମ୍ବର"],
  },
  punjabi: {
    days: ["ਐਤਵਾਰ", "ਸੋਮਵਾਰ", "ਮੰਗਲਵਾਰ", "ਬੁੱਧਵਾਰ", "ਵੀਰਵਾਰ", "ਸ਼ੁੱਕਰਵਾਰ", "ਸ਼ਨਿੱਚਰਵਾਰ"],
    short: ["ਐਤ", "ਸੋਮ", "ਮੰਗਲ", "ਬੁੱਧ", "ਵੀਰ", "ਸ਼ੁੱਕਰ", "ਸ਼ਨਿੱਚਰ"],
    months: ["ਜਨਵਰੀ", "ਫ਼ਰਵਰੀ", "ਮਾਰਚ", "ਅਪ੍ਰੈਲ", "ਮਈ", "ਜੂਨ", "ਜੁਲਾਈ", "ਅਗਸਤ", "ਸਤੰਬਰ", "ਅਕਤੂਬਰ", "ਨਵੰਬਰ", "ਦਸੰਬਰ"],
  },
};

/** Dates come from the server as the player's own calendar days, such as 2026-12-25. */
function show(iso: string, parts: Intl.DateTimeFormatOptions): string {
  const date = new Date(`${iso}T00:00`);
  const names = NAMES[currentLanguage()];
  if (!names) return date.toLocaleDateString(locale(), parts);
  return [
    parts.weekday && (parts.weekday === "long" ? names.days : names.short)[date.getDay()],
    parts.day && date.getDate(),
    parts.month && names.months[date.getMonth()],
    parts.year && date.getFullYear(),
  ].filter(Boolean).join(" ");
}

export const longDay = (iso: string) => show(iso, { day: "numeric", month: "long", year: "numeric" });
export const shortDay = (iso: string) => show(iso, { day: "numeric", month: "short" });
/** Such as “December 2026”, for a day in that month. */
export const monthOf = (iso: string) => show(iso, { month: "long", year: "numeric" });
export const weekday = (iso: string) => show(iso, { weekday: "long" });
/** Monday to Sunday, such as “Mon”. The week it reads them from does not matter. */
export const weekdays = () => Array.from({ length: 7 }, (_, n) => show(`2026-12-${21 + n}`, { weekday: "short" }));
/** Such as “Fri 25 Dec”. */
export const dayAndDate = (iso: string) => show(iso, { weekday: "short", day: "numeric", month: "short" }).replace(",", "");
