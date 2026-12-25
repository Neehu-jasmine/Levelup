import { t } from "@/lib/text";

export function FanNote({ className = "" }: { className?: string }) {
  return (
    <p className={`text-sm ${className}`}>
      {t("A fan project, not affiliated with or endorsed by the owners of Naruto, Avengers or Harry Potter. Mentors, writing and artwork are original.")}
    </p>
  );
}
