import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";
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
import { api, queryKeys } from "@/services/api";
import type { EvaluationStage, EvaluationWorkflowItem } from "@/types";

const STAGE_COLORS: Record<EvaluationStage, string> = {
  Draft: "bg-muted text-muted-foreground border-border",
  "Pending Supervisor": "bg-amber-500/10 text-amber-600 border-amber-500/30",
  "Pending HR": "bg-blue-500/10 text-blue-600 border-blue-500/30",
  Completed: "bg-green-500/10 text-green-600 border-green-500/30",
};

function getCurrentUserRole(): string | null {
  if (typeof window === "undefined") return null;
  for (const key of ["wps.user", "wps.currentUser", "user", "currentUser"]) {
    try {
      const raw = window.localStorage.getItem(key);
      if (!raw) continue;
      const parsed = JSON.parse(raw) as { role?: unknown };
      if (typeof parsed?.role === "string") return parsed.role;
    } catch {
      // ignore malformed values
    }
  }
  return null;
}

interface HeadingMeta {
  title: string;
  description: string;
}

function headingForRole(role: string | null): HeadingMeta {
  if (role === "employee") {
    return {
      title: "Your evaluations awaiting self-submission",
      description:
        "Submit your self-evaluation to send it to your supervisor for review.",
    };
  }
  if (role === "supervisor") {
    return {
      title: "Evaluations awaiting your review",
      description:
        "Review each employee's self-evaluation, then submit your supervisor rating.",
    };
  }
  if (role === "admin" || role === "hr") {
    return {
      title: "Evaluations awaiting HR finalization",
      description:
        "Supervisor reviews are complete. Finalize each evaluation to close the 360 cycle.",
    };
  }
  return {
    title: "Evaluation workflow",
    description: "Pending evaluations requiring your action.",
  };
}

function StatusBadge({ status }: { status: EvaluationStage }) {
  return (
    <span
      className={[
        "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold",
        STAGE_COLORS[status],
      ].join(" ")}
    >
      {status}
    </span>
  );
}

function PendingRow({ item }: { item: EvaluationWorkflowItem }) {
  return (
    <TableRow className="odd:bg-card even:bg-muted/40">
      <TableCell className="font-medium">{item.employee_name}</TableCell>
      <TableCell className="text-muted-foreground text-sm">
        {new Date(item.evaluation_date).toLocaleDateString()}
      </TableCell>
      <TableCell>
        <StatusBadge status={item.status} />
      </TableCell>
      <TableCell className="text-right">
        <Link
          to="/evaluations/$id"
          params={{ id: String(item.id) }}
          className="inline-flex"
        >
          <Button size="sm" variant="outline">
            Review
            <ArrowRight className="ml-1 size-3" />
          </Button>
        </Link>
      </TableCell>
    </TableRow>
  );
}

export function EvaluationWorkflowPage() {
  const role = getCurrentUserRole();
  const heading = headingForRole(role);
  const workflow = useQuery({
    queryKey: queryKeys.workflowPending,
    queryFn: () => api.getPendingWorkflow(),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-foreground text-xl font-semibold">{heading.title}</h1>
        <p className="text-muted-foreground mt-1 text-sm">{heading.description}</p>
      </div>

      {workflow.isLoading ? (
        <Skeleton className="h-48 w-full" />
      ) : workflow.isError ? (
        <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
          {workflow.error instanceof Error
            ? workflow.error.message
            : "Could not load workflow."}
        </div>
      ) : !workflow.data || workflow.data.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-muted-foreground text-sm">
            Nothing pending your action right now.
          </p>
        </Card>
      ) : (
        <Card className="p-0">
          <div className="border-border overflow-hidden rounded-lg border-0">
            <Table>
              <TableHeader className="bg-muted">
                <TableRow>
                  <TableHead>Employee</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {workflow.data.map((item) => (
                  <PendingRow key={item.id} item={item} />
                ))}
              </TableBody>
            </Table>
          </div>
        </Card>
      )}
    </div>
  );
}
