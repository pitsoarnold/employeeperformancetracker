import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { api, queryKeys } from "@/services/api";

export function IncentiveCard({
  evaluationId,
  enabled,
}: {
  evaluationId: string;
  enabled: boolean;
}) {
  const incentive = useQuery({
    queryKey: queryKeys.incentive(evaluationId),
    queryFn: () => api.getIncentive(evaluationId),
    enabled,
  });
  if (!enabled) return null;
  if (incentive.isLoading) return <Card className="p-6">Loading incentive…</Card>;
  if (incentive.isError) return null;
  const data = incentive.data;
  if (!data) return null;

  return (
    <Card className="p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold">Incentive recommendation</h3>
          <p className="text-muted-foreground text-sm">{data.explanation}</p>
        </div>
        <Badge variant={data.eligible ? "default" : "secondary"}>{data.band}</Badge>
      </div>
      <div className="mt-4 space-y-2">
        <div className="flex justify-between text-sm">
          <span>Performance {data.performance_percentage.toFixed(1)}%</span>
          <span>Bonus {data.bonus_percentage.toFixed(1)}%</span>
        </div>
        <div className="bg-muted h-3 overflow-hidden rounded-full">
          <div className="h-full bg-amber-500" style={{ width: `${Math.min(data.bonus_percentage * 2, 100)}%` }} />
        </div>
      </div>
    </Card>
  );
}
