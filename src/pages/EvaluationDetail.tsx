import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowLeft, Download, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScoreBadge } from "@/components/ScoreBadge";
import { api, queryKeys } from "@/services/api";

export function EvaluationDetailPage({ id }: { id: string }) {
  const [downloading, setDownloading] = useState(false);
  const evaluation = useQuery({
    queryKey: queryKeys.evaluation(id),
    queryFn: () => api.getEvaluation(id),
  });

  const employeeQuery = useQuery({
    queryKey: queryKeys.employee(evaluation.data?.employee_id ?? ""),
    queryFn: () => api.getEmployee(evaluation.data!.employee_id),
    enabled: Boolean(evaluation.data?.employee_id),
  });

  async function handleDownload() {
    setDownloading(true);
    try {
      await api.downloadReport(id);
      toast.success("Report downloaded");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Download failed");
    } finally {
      setDownloading(false);
    }
  }

  if (evaluation.isLoading) {
    return <Skeleton className="h-64 w-full" />;
  }

  if (evaluation.isError || !evaluation.data) {
    return (
      <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
        {evaluation.error instanceof Error ? evaluation.error.message : "Evaluation not found"}
      </div>
    );
  }

  const data = evaluation.data;
  const employeeName = data.employee_name ?? employeeQuery.data?.name ?? "Employee";

  return (
    <div className="space-y-6">
      <Link
        to="/employees/$id"
        params={{ id: data.employee_id }}
        className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 text-sm"
      >
        <ArrowLeft className="size-4" />
        Back to employee
      </Link>

      <Card className="p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-foreground text-lg font-semibold">
              <Link
                to="/employees/$id"
                params={{ id: data.employee_id }}
                className="hover:text-primary"
              >
                {employeeName}
              </Link>
            </h2>
            <p className="text-muted-foreground text-sm">
              Evaluated {new Date(data.evaluation_date).toLocaleDateString()} by {data.created_by}
            </p>
            <div className="mt-3 flex items-center gap-2">
              <ScoreBadge score={data.overall_score} />
              <ScoreBadge score={data.overall_percentage / 20} suffix="" className="hidden" />
              <span className="border-primary/30 bg-primary/10 text-primary inline-flex items-center rounded-md border px-2 py-0.5 text-sm font-semibold tabular-nums">
                {data.overall_percentage.toFixed(1)}%
              </span>
            </div>
          </div>
          <Button onClick={handleDownload} disabled={downloading}>
            {downloading ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <Download className="size-4" />
            )}
            Download PDF Report
          </Button>
        </div>
      </Card>

      <Card className="p-6">
        <h3 className="text-foreground font-semibold">Dimension scores</h3>
        <div className="border-border overflow-hidden rounded-lg border">
          <Table>
            <TableHeader className="bg-muted">
              <TableRow>
                <TableHead>Dimension</TableHead>
                <TableHead>Weight</TableHead>
                <TableHead>Score</TableHead>
                <TableHead>Comment</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.dimensions.map((dimension) => (
                <TableRow key={dimension.id} className="odd:bg-card even:bg-muted/40">
                  <TableCell className="font-medium">{dimension.dimension_name}</TableCell>
                  <TableCell className="tabular-nums">{dimension.weight}</TableCell>
                  <TableCell>
                    <ScoreBadge score={dimension.score} />
                  </TableCell>
                  <TableCell className="text-muted-foreground max-w-md text-sm">
                    {dimension.comment || "—"}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Card>

      {data.overall_comment ? (
        <Card className="p-6">
          <h3 className="text-foreground font-semibold">Overall comment</h3>
          <p className="text-muted-foreground text-sm whitespace-pre-wrap">
            {data.overall_comment}
          </p>
        </Card>
      ) : null}
    </div>
  );
}
