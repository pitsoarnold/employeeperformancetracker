import { useQuery } from "@tanstack/react-query";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, queryKeys } from "@/services/api";

function ScoreBar({ label, value }: { label: string; value: number | null }) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-semibold">
          {value === null ? "Not scored" : `${value.toFixed(0)}%`}
        </span>
      </div>
      <progress
        className="h-2 w-full overflow-hidden rounded-full accent-[var(--wps-green)]"
        max={100}
        value={value ?? 0}
        aria-label={`${label}: ${value === null ? "not scored" : `${value.toFixed(0)} percent`}`}
      />
    </div>
  );
}

export function PerformanceOverview() {
  const performance = useQuery({
    queryKey: queryKeys.performance,
    queryFn: api.getPerformanceOverview,
  });

  return (
    <Card className="space-y-4 p-6">
      <div>
        <h2 className="text-foreground font-semibold">Workplan and report intelligence</h2>
        <p className="text-muted-foreground mt-1 text-sm">
          Performance Index = the equally weighted average of report completion and the latest HR
          score.
        </p>
      </div>
      {performance.isError ? (
        <p className="text-destructive text-sm" role="alert">
          {performance.error.message}
        </p>
      ) : null}
      {performance.isLoading ? (
        <Skeleton className="h-40 w-full" />
      ) : (performance.data ?? []).length === 0 ? (
        <p className="text-muted-foreground text-sm">
          No employee performance data is available yet.
        </p>
      ) : (
        <ul className="grid gap-3 lg:grid-cols-2">
          {performance.data?.map((item) => (
            <li key={item.employee_id} className="rounded-lg border p-4">
              <div className="mb-3 flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-medium">{item.employee_name}</h3>
                  <p className="text-muted-foreground text-sm">{item.department}</p>
                  <p className="text-muted-foreground mt-1 text-xs">
                    {item.workplan_title ?? "No workplan submitted"}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-muted-foreground text-xs">Performance Index</p>
                  <p className="text-primary text-xl font-bold">
                    {item.performance_index === null
                      ? "—"
                      : `${item.performance_index.toFixed(1)}%`}
                  </p>
                </div>
              </div>
              <div className="space-y-3">
                <ScoreBar label="Self-reported completion" value={item.self_reported_percentage} />
                <ScoreBar label="Supervisor / HR score" value={item.supervisor_score} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
