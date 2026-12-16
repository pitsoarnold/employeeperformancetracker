import { cn } from "@/lib/utils";

interface ScoreBadgeProps {
  score: number | null | undefined;
  suffix?: string;
  className?: string;
}

export function ScoreBadge({ score, suffix, className }: ScoreBadgeProps) {
  if (score === null || score === undefined) {
    return <span className="text-muted-foreground">—</span>;
  }

  const tone =
    score >= 4
      ? "bg-success/10 text-success border-success/30"
      : score >= 3
        ? "bg-warning/10 text-warning border-warning/30"
        : "bg-destructive/10 text-destructive border-destructive/30";

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-sm font-semibold tabular-nums",
        tone,
        className,
      )}
    >
      {Number.isInteger(score) ? String(score) : score.toFixed(1).replace(/0$/, "")}
      {suffix}
    </span>
  );
}
