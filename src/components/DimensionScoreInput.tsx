import { Card } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { SCORE_LABELS, type DimensionDefinition } from "@/constants/dimensions";
import { cn } from "@/lib/utils";

interface DimensionScoreInputProps {
  index: number;
  dimension: DimensionDefinition;
  score: number | null;
  comment: string;
  error?: string;
  onScoreChange: (score: number) => void;
  onCommentChange: (comment: string) => void;
}

export function DimensionScoreInput({
  index,
  dimension,
  score,
  comment,
  error,
  onScoreChange,
  onCommentChange,
}: DimensionScoreInputProps) {
  const groupId = `dimension-${index}`;

  return (
    <Card className="gap-4 p-6">
      <div>
        <p className="text-foreground font-semibold">
          {index + 1}. {dimension.name} <span className="text-destructive">*</span>
        </p>
        <p className="text-muted-foreground mt-1 text-sm">{dimension.description}</p>
      </div>

      <fieldset>
        <legend className="sr-only">Score for {dimension.name}</legend>
        <div className="grid gap-2 sm:grid-cols-5">
          {[1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5].map((value) => (
            <label
              key={value}
              className={cn(
                "focus-within:ring-ring flex cursor-pointer flex-col gap-1 rounded-md border p-3 text-sm transition-colors focus-within:ring-2",
                score === value
                  ? "border-primary bg-primary/5 text-primary"
                  : "border-border hover:bg-muted",
              )}
            >
              <span className="flex items-center gap-2 font-semibold">
                <input
                  type="radio"
                  name={groupId}
                  value={value}
                  checked={score === value}
                  onChange={() => onScoreChange(value)}
                  className="accent-primary size-4"
                />
                {value}
              </span>
              <span className="text-muted-foreground text-xs">{SCORE_LABELS[value]}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="space-y-1.5">
        <Label htmlFor={`${groupId}-comment`}>Comment (optional)</Label>
        <Textarea
          id={`${groupId}-comment`}
          value={comment}
          maxLength={500}
          rows={2}
          placeholder="Add supporting detail…"
          onChange={(event) => onCommentChange(event.target.value)}
        />
        <p className="text-muted-foreground text-xs">{comment.length}/500 characters</p>
      </div>

      {error ? <p className="text-destructive text-sm">{error}</p> : null}
    </Card>
  );
}
