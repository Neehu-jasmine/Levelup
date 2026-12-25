/** Dates come from the server as the player's own calendar days, such as 2026-12-25. */
const at = (iso: string) => new Date(`${iso}T00:00`);

export const longDay = (iso: string) => at(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
export const shortDay = (iso: string) => at(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
export const weekday = (iso: string) => at(iso).toLocaleDateString("en-GB", { weekday: "long" });
