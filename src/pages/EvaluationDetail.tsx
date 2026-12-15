import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowLeft, Check, Download, Loader2 } from "lucide-react";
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
import { StageSubmissionModal, type Stage } from "@/components/StageSubmissionModal";
import { RaciPanel } from "@/components/RaciPanel";
import { IncentiveCard } from "@/components/IncentiveCard";
import { api, queryKeys } from "@/services/api";
import type { DimensionRating, EvaluationStage } from "@/types";
import { useAuth } from "@/context/AuthContext";

const STAGES: EvaluationStage[] = ["Draft", "Pending Supervisor", "Pending HR", "Completed"];

const STAGE_COLORS: Record<EvaluationStage, string> = {
  Draft: "bg-muted text-muted-foreground border-border",
  "Pending Supervisor": "bg-amber-500/10 text-amber-600 border-amber-500/30",
  "Pending HR": "bg-blue-500/10 text-blue-600 border-blue-500/30",
  Completed: "bg-green-500/10 text-green-600 border-green-500/30",
};

/**
 * Best-effort role lookup. Different apps persist the user under different keys;
 * we try the common ones. If none are found, callers should fall back to showing
 * the action and let the backend enforce permission (403).
 */
function actionForStatus(status: EvaluationStage): { stage: Stage; cta: string } | null {
  if (status === "Draft") return { stage: "self", cta: "Submit self-evaluation" };
  if (status === "Pending Supervisor")
    return { stage: "supervisor", cta: "Submit supervisor review" };
  if (status === "Pending HR") return { stage: "hr", cta: "Finalize evaluation" };
  return null;
}

function roleCanAct(role: string | null, stage: Stage): boolean {
  if (role === null) return true; // unknown role → backend enforces
  if (stage === "self") return role === "employee";
  if (stage === "supervisor") return role === "supervisor";
  return role === "admin" || role === "hr";
}

function StageProgress({ status }: { status: EvaluationStage }) {
  const currentIndex = STAGES.indexOf(status);
  return (
    <Card className="p-4">
      <div className="flex items-center gap-2">
        {STAGES.map((stage, i) => {
          const reached = i <= currentIndex;
          const isCurrent = i === currentIndex;
          return (
            <div key={stage} className="flex flex-1 items-center gap-2">
              <div
                className={[
                  "flex size-8 shrink-0 items-center justify-center rounded-full border text-xs font-semibold transition",
                  reached
                    ? "bg-primary text-primary-foreground border-primary"
                    : "bg-muted text-muted-foreground border-border",
                  isCurrent ? "ring-primary/40 ring-2" : "",
                ].join(" ")}
              >
                {reached && i < currentIndex ? <Check className="size-4" /> : i + 1}
              </div>
              <p
                className={[
                  "min-w-0 flex-1 truncate text-xs font-medium",
                  reached ? "text-foreground" : "text-muted-foreground",
                ].join(" ")}
              >
                {stage}
              </p>
              {i < STAGES.length - 1 ? (
                <div
                  className={["h-0.5 flex-1", i < currentIndex ? "bg-primary" : "bg-border"].join(
                    " ",
                  )}
                />
              ) : null}
            </div>
          );
        })}
      </div>
    </Card>
  );
}

interface ComparisonRow {
  name: string;
  initial?: number;
  self?: number;
  supervisor?: number;
  hr?: number;
}

function buildComparisonRows(
  initial: { dimension_name: string; score: number }[],
  self: DimensionRating[] | null | undefined,
  supervisor: DimensionRating[] | null | undefined,
  hr: DimensionRating[] | null | undefined,
): ComparisonRow[] {
  const map = new Map<string, ComparisonRow>();
  for (const d of initial) map.set(d.dimension_name, { name: d.dimension_name, initial: d.score });
  const merge = (
    ratings: DimensionRating[] | null | undefined,
    field: "self" | "supervisor" | "hr",
  ) => {
    for (const d of ratings ?? []) {
      const row = map.get(d.dimension_name) ?? { name: d.dimension_name };
      row[field] = d.score;
      map.set(d.dimension_name, row);
    }
  };
  merge(self, "self");
  merge(supervisor, "supervisor");
  merge(hr, "hr");
  return Array.from(map.values());
}

export function EvaluationDetailPage({ id }: { id: string }) {
  const { user } = useAuth();
  const [downloading, setDownloading] = useState(false);
  const [submitStage, setSubmitStage] = useState<Stage | null>(null);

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
  const status: EvaluationStage = data.status ?? "Draft";
  const employeeName = data.employee_name ?? employeeQuery.data?.name ?? "Employee";
  const role = user?.role ?? null;
  const action = actionForStatus(status);
  const canAct = action !== null && roleCanAct(role, action.stage);

  const comparisonRows = buildComparisonRows(
    data.dimensions.map((d) => ({ dimension_name: d.dimension_name, score: d.score })),
    data.employee_self_rating,
    data.supervisor_rating,
    data.hr_final_rating,
  );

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
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-foreground text-lg font-semibold">
                <Link
                  to="/employees/$id"
                  params={{ id: data.employee_id }}
                  className="hover:text-primary"
                >
                  {employeeName}
                </Link>
              </h2>
              <span
                className={[
                  "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold",
                  STAGE_COLORS[status],
                ].join(" ")}
              >
                {status}
              </span>
            </div>
            <p className="text-muted-foreground text-sm">
              Evaluated {new Date(data.evaluation_date).toLocaleDateString()} by {data.created_by}
            </p>
            <div className="mt-3 flex items-center gap-2">
              <ScoreBadge score={data.overall_score} />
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

      <StageProgress status={status} />

      {action && canAct ? (
        <Card className="border-primary/30 bg-primary/5 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-foreground font-semibold">Action required</h3>
              <p className="text-muted-foreground text-sm">
                {action.stage === "self" &&
                  "Submit your self-evaluation to start the review cycle."}
                {action.stage === "supervisor" &&
                  "Review the self-evaluation and submit your supervisor rating."}
                {action.stage === "hr" && "Finalize the evaluation to close the 360 review cycle."}
              </p>
            </div>
            <Button onClick={() => setSubmitStage(action.stage)}>{action.cta}</Button>
          </div>
        </Card>
      ) : null}

      <Card className="p-6">
        <h3 className="text-foreground mb-3 font-semibold">360 rating comparison</h3>
        <div className="border-border overflow-hidden rounded-lg border">
          <Table>
            <TableHeader className="bg-muted">
              <TableRow>
                <TableHead>Dimension</TableHead>
                <TableHead>Initial</TableHead>
                <TableHead>Self</TableHead>
                {role !== "employee" || status === "Completed" ? (
                  <TableHead>Supervisor</TableHead>
                ) : null}
                {role === "admin" ||
                role === "hr" ||
                ((role === "supervisor" || role === "employee") && status === "Completed") ? (
                  <TableHead>HR</TableHead>
                ) : null}
              </TableRow>
            </TableHeader>
            <TableBody>
              {comparisonRows.map((row) => (
                <TableRow key={row.name} className="odd:bg-card even:bg-muted/40">
                  <TableCell className="font-medium">{row.name}</TableCell>
                  <TableCell>
                    {row.initial !== undefined ? <ScoreBadge score={row.initial} /> : "—"}
                  </TableCell>
                  <TableCell>
                    {row.self !== undefined ? <ScoreBadge score={row.self} /> : "—"}
                  </TableCell>
                  {role !== "employee" || status === "Completed" ? (
                    <TableCell>
                      {row.supervisor !== undefined ? <ScoreBadge score={row.supervisor} /> : "—"}
                    </TableCell>
                  ) : null}
                  {role === "admin" ||
                  role === "hr" ||
                  ((role === "supervisor" || role === "employee") && status === "Completed") ? (
                    <TableCell>
                      {row.hr !== undefined ? <ScoreBadge score={row.hr} /> : "—"}
                    </TableCell>
                  ) : null}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Card>

      <IncentiveCard
        evaluationId={id}
        enabled={status === "Completed" && (role === "hr" || role === "admin")}
      />

      {data.overall_comment ? (
        <Card className="p-6">
          <h3 className="text-foreground font-semibold">Overall comment</h3>
          <p className="text-muted-foreground text-sm whitespace-pre-wrap">
            {data.overall_comment}
          </p>
        </Card>
      ) : null}

      <RaciPanel
        stage={
          status === "Draft"
            ? "self_eval"
            : status === "Pending Supervisor"
              ? "supervisor_eval"
              : status === "Pending HR"
                ? "hr_finalize"
                : "hr_finalize"
        }
        role={role}
      />

      {submitStage ? (
        <StageSubmissionModal
          open={Boolean(submitStage)}
          onOpenChange={(open) => {
            if (!open) setSubmitStage(null);
          }}
          evaluation={data}
          stage={submitStage}
        />
      ) : null}
    </div>
  );
}
