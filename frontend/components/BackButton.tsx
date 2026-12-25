import { Icon } from "./Icon";
import { t } from "@/lib/text";

export function BackButton({ onClick, className = "" }: { onClick: () => void; className?: string }) {
  return (
    <button type="button" aria-label={t("Go back")} onClick={onClick} className={`plate grid size-12 place-items-center p-0 pb-1 ${className}`}>
      <Icon name="left" />
    </button>
  );
}
