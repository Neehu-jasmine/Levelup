import { t } from "@/lib/text";

/** `fresh` is for choosing a new login rather than typing one that exists. */
export function LoginFields({ fresh = false }: { fresh?: boolean }) {
  return (
    <>
      <label className="grid gap-2 font-bold">
        {t("Login name")}
        <input name="name" required minLength={3} maxLength={30} autoComplete="username" autoCapitalize="none" spellCheck={false} className="field" />
        {fresh && <span className="font-normal text-[var(--soft)]">{t("Any name but your email address.")}</span>}
      </label>
      <label className="grid gap-2 font-bold">
        {t("Password")}
        <input name="password" type="password" required minLength={8} maxLength={128} autoComplete={fresh ? "new-password" : "current-password"} className="field" />
        {fresh && <span className="font-normal text-[var(--soft)]">{t("8 characters or more. We don’t ask for an email, so a forgotten password can’t be reset.")}</span>}
      </label>
    </>
  );
}
