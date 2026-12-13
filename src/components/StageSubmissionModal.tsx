import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ScoreBadge } from "@/components/ScoreBadge";
import { api, queryKeys } from "@/services/api";
import type { DimensionRating, Evaluation, EvaluationStageSubmission } from "@/types";

export type Stage = "self" | "supervisor" | "hr";

const STAGE_META: Record<Stage, { title: string; description: string; cta: string }> = {
  self: {
    title: "Submit self-evaluation",
    description:
      "Rate your own performance for each dimension. Your supervisor will see these scores.",
    cta: "Submit to supervisor",
  },
  supervisor: {
    title: "Submit supervisor review",
    description:
      "Rate the employee's performance. Their self-evaluation is shown in the comparison table on the previous page.",
    cta: "Submit to HR",
  },
  hr: {
    title: "Finalize evaluation",
    description:
      "Provide the final HR rating. This will complete the 360 evaluation cycle and lock the score.",
    cta: "Finalize evaluation",
  },
};

function buildInitialDimensions(evaluation: Evaluation, stage: Stage): DimensionRating[] {
  const previous =
    stage === "self"
      ? null
      : stage === "supervisor"
        ? evaluation.employee_self_rating
        : evaluation.supervisor_rating;
  const previousByName = new Map(
    (previous ?? []).map((d) => [d.dimension_name, d] as const),
  );
  return evaluation.dimensions.map<DimensionRating>((d) => {
    const prev = previousByName.get(d.dimension_name);
    return {
      dimension_name: d.dimension_name,
      score: prev?.score ?? d.score,
      weight: d.weight,
      comment: prev?.comment,
    };
  });
}

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  evaluation: Evaluation;
  stage: Stage;
}

export function StageSubmissionModal({ open, onOpenChange, evaluation, stage }: Props) {
  const queryClient = useQueryClient();
  const [dimensions, setDimensions] = useState<DimensionRating[]>(() =>
    buildInitialDimensions(evaluation, stage),
  );
  const [overallComment, setOverallComment] = useState(evaluation.overall_comment ?? "");
  const meta = STAGE_META[stage];

  useEffect(() => {
    if (!open) return;
    setDimensions(buildInitialDimensions(evaluation, stage));
    setOverallComment(evaluation.overall_comment ?? "");
  }, [open, evaluation, stage]);

  const mutation = useMutation({
    mutationFn: async (payload: EvaluationStageSubmission) => {
      if (stage === "self") return api.submitSelfEvaluation(evaluation.id, payload);
      if (stage === "supervisor") return api.submitSupervisorEvaluation(evaluation.id, payload);
      return api.finalizeEvaluation(evaluation.id, payload);
    },
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKeys.evaluation(evaluation.id), updated);
      queryClient.invalidateQueries({ queryKey: queryKeys.workflowPending });
      queryClient.invalidateQueries({ queryKey: queryKeys.evaluationFeedback(evaluation.id) });
      toast.success("Stage submitted");
      onOpenChange(false);
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : "Submission failed");
    },
  });

  const updateDimension = (index: number, patch: Partial<DimensionRating>) => {
    setDimensions((prev) => prev.map((d, i) => (i === index ? { ...d, ...patch } : d)));
  };

  const handleSubmit = () => {
    const payload: EvaluationStageSubmission = {
      dimensions: dimensions.map((d) => ({
        dimension_name: d.dimension_name,
        score: d.score,
        weight: d.weight,
        comment: d.comment?.trim() || undefined,
      })),
      overall_comment: overallComment.trim() || undefined,
    };
    mutation.mutate(payload);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{meta.title}</DialogTitle>
          <DialogDescription>{meta.description}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {dimensions.map((dim, index) => (
            <div key={dim.dimension_name} className="border-border rounded-lg border p-3">
              <div className="flex items-center justify-between gap-2">
                <Label className="font-medium">{dim.dimension_name}</Label>
                <div className="flex items-center gap-2">
                  <ScoreBadge score={dim.score} />
                  <span className="text-muted-foreground text-xs">weight {dim.weight}</span>
                </div>
              </div>
              <input
                type="range"
                min={1}
                max={5}
                step={1}
                value={dim.score}
                onChange={(e) => updateDimension(index, { score: Number(e.target.value) })}
                className="accent-primary mt-2 w-full"
              />
              <Textarea
                className="mt-2"
                placeholder="Optional comment"
                value={dim.comment ?? ""}
                onChange={(e) => updateDimension(index, { comment: e.target.value })}
                rows={2}
              />
            </div>
          ))}

          <div>
            <Label htmlFor="overall-comment">Overall comment</Label>
            <Textarea
              id="overall-comment"
              className="mt-1"
              placeholder="Summary remarks for this stage"
              value={overallComment}
              onChange={(e) => setOverallComment(e.target.value)}
              rows={3}
            />
          </div>
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={mutation.isPending}
          >
            Cancel
          </Button>
          <Button onClick={handleSubmit} disabled={mutation.isPending}>
            {mutation.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
            {meta.cta}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
