import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { DimensionScoreInput } from "@/components/DimensionScoreInput";
import { DIMENSIONS, weightedAverage } from "@/constants/dimensions";
import { api, queryKeys } from "@/services/api";

function today() {
  return new Date().toISOString().slice(0, 10);
}

export function EvaluationFormPage({ id }: { id: string }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const employee = useQuery({
    queryKey: queryKeys.employee(id),
    queryFn: () => api.getEmployee(id),
  });

  const [scores, setScores] = useState<Record<string, number | null>>(() =>
    Object.fromEntries(DIMENSIONS.map((d) => [d.name, null])),
  );
  const [comments, setComments] = useState<Record<string, string>>(() =>
    Object.fromEntries(DIMENSIONS.map((d) => [d.name, ""])),
  );
  const [overallComment, setOverallComment] = useState("");
  const [date, setDate] = useState(today());
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [apiError, setApiError] = useState<string | null>(null);

  const average = useMemo(() => weightedAverage(scores), [scores]);

  const submit = useMutation({
    mutationFn: () =>
      api.createEvaluation({
        employee_id: id,
        evaluation_date: date,
        dimensions: DIMENSIONS.map((dimension) => {
          const comment = comments[dimension.name]?.trim();
          return {
            dimension_name: dimension.name,
            score: scores[dimension.name] as number,
            ...(comment ? { comment } : {}),
          };
        }),
        ...(overallComment.trim() ? { overall_comment: overallComment.trim() } : {}),
      }),
    onSuccess: async () => {
      toast.success("Evaluation saved");
      await queryClient.invalidateQueries({ queryKey: queryKeys.employeeEvaluations(id) });
      await queryClient.invalidateQueries({ queryKey: queryKeys.dashboard });
      await queryClient.invalidateQueries({ queryKey: queryKeys.employees });
      await navigate({ to: "/employees/$id", params: { id } });
    },
    onError: (error) =>
      setApiError(error instanceof Error ? error.message : "Failed to save evaluation"),
  });

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setApiError(null);
    const next: Record<string, string> = {};
    for (const dimension of DIMENSIONS) {
      const score = scores[dimension.name];
      if (typeof score !== "number") next[dimension.name] = "Please select a score from 1 to 5";
      if ((comments[dimension.name]?.length ?? 0) > 500)
        next[dimension.name] = "Comment must be 500 characters or fewer";
    }
    if (!date) next["date"] = "Evaluation date is required";
    else if (date > today()) next["date"] = "Evaluation date cannot be in the future";
    if (overallComment.length > 1000)
      next["overall"] = "Overall comment must be 1000 characters or fewer";
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    submit.mutate();
  }

  return (
    <div className="space-y-6">
      <Link
        to="/employees/$id"
        params={{ id }}
        className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 text-sm"
      >
        <ArrowLeft className="size-4" />
        Back to employee
      </Link>

      <Card className="p-6">
        {employee.isLoading ? (
          <Skeleton className="h-12 w-64" />
        ) : (
          <div>
            <h2 className="text-foreground text-lg font-semibold">
              New evaluation — {employee.data?.name}
            </h2>
            <p className="text-muted-foreground text-sm">
              {employee.data?.department} · {employee.data?.job_title}
            </p>
          </div>
        )}
      </Card>

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        {DIMENSIONS.map((dimension, index) => (
          <DimensionScoreInput
            key={dimension.name}
            index={index}
            dimension={dimension}
            score={scores[dimension.name] ?? null}
            comment={comments[dimension.name] ?? ""}
            {...(errors[dimension.name] ? { error: errors[dimension.name] } : {})}
            onScoreChange={(score) => setScores((prev) => ({ ...prev, [dimension.name]: score }))}
            onCommentChange={(comment) =>
              setComments((prev) => ({ ...prev, [dimension.name]: comment }))
            }
          />
        ))}

        <Card className="gap-4 p-6">
          <h3 className="text-foreground font-semibold">Summary</h3>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="overall-score">Overall Score (1-5)</Label>
              <Input id="overall-score" readOnly value={average.toFixed(2)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="overall-percentage">Overall Percentage</Label>
              <Input id="overall-percentage" readOnly value={`${(average * 20).toFixed(1)}%`} />
            </div>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="evaluation-date">
              Evaluation Date <span className="text-destructive">*</span>
            </Label>
            <Input
              id="evaluation-date"
              type="date"
              max={today()}
              value={date}
              onChange={(event) => setDate(event.target.value)}
              className="sm:w-56"
            />
            {errors["date"] ? <p className="text-destructive text-sm">{errors["date"]}</p> : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="overall-comment">Overall comment (optional)</Label>
            <Textarea
              id="overall-comment"
              rows={4}
              maxLength={1000}
              value={overallComment}
              onChange={(event) => setOverallComment(event.target.value)}
            />
            <p className="text-muted-foreground text-xs">{overallComment.length}/1000 characters</p>
            {errors["overall"] ? (
              <p className="text-destructive text-sm">{errors["overall"]}</p>
            ) : null}
          </div>

          {apiError ? (
            <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
              {apiError}
            </div>
          ) : null}

          <div className="flex gap-2">
            <Button type="submit" disabled={submit.isPending}>
              {submit.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
              Save Evaluation
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate({ to: "/employees/$id", params: { id } })}
            >
              Cancel
            </Button>
          </div>
        </Card>
      </form>
    </div>
  );
}
