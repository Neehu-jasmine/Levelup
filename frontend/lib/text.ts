import { create } from "zustand";
import { LANGUAGES, type Language } from "./languages";

type Values = Record<string, string | number | null>;
type Words = Record<string, string>;

const SAVED = "levelup-language";
const useWords = create<{ language: Language; words: Words }>(() => ({ language: "english", words: {} }));

/**
 * The app's own words in the player's language. The English text is the key, so a line nobody has
 * translated yet is simply shown in English. Never pass it something a player wrote.
 */
export function t(english: string, values: Values = {}): string {
  const line = useWords.getState().words[english] ?? english;
  return line.replace(/\{(\w+)\}/g, (slot, name) => String(values[name] ?? slot));
}

/** One line for a single thing and another for any other number of them. */
export const plural = (n: number, one: string, many: string, values: Values = {}) => t(n === 1 ? one : many, { n, ...values });

/** For a line that already has a number in it, such as “Train on 3 days this week” from the server. */
export const numbered = (english: string) => {
  const [number] = english.match(/\d+/) ?? [];
  const { words } = useWords.getState();
  return english in words || !number ? t(english) : t(english.replace(number, "{n}"), { n: number });
};

/** The chosen language. Every page calls this, so that all of it is written again when the words change. */
export const useLanguage = () => {
  useWords((state) => state.words);
  return useWords((state) => state.language);
};

export const currentLanguage = () => useWords.getState().language;

/** Such as te-IN. Numbers stay 0 to 9, like everywhere else in the app. */
export const locale = () => {
  const language = currentLanguage();
  // Hinglish says its dates in English too.
  return language === "english" || language === "hinglish" ? "en-GB" : `${LANGUAGES.find(({ value }) => value === language)!.code}-u-nu-latn`;
};

/** A language in its own words, such as “తెలుగు”. */
export const languageName = (tag: string) =>
  LANGUAGES.find(({ code }) => code === tag || code.split("-")[0] === tag)!.label;

export async function setLanguage(language: Language) {
  if (language === useWords.getState().language) return;
  localStorage.setItem(SAVED, language);
  document.documentElement.lang = LANGUAGES.find(({ value }) => value === language)!.code;
  useWords.setState({ language });
  // Without its word list the app stays readable, in English.
  const words: Words = language === "english" ? {} : await fetch(`/text/${language}.json`).then((file) => file.json()).catch(() => ({}));
  if (language === useWords.getState().language) useWords.setState({ words });
}

/** Goes back to the language this browser used last time. */
export function restoreLanguage() {
  const saved = LANGUAGES.find(({ value }) => value === localStorage.getItem(SAVED));
  if (saved) void setLanguage(saved.value);
}
