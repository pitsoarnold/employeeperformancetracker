import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, ClipboardList, Eye, Pencil } from "lucide-react";
import { Badge } from "@/components/ui/badge";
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
import { EmptyState } from "@/components/EmptyState";
import { ScoreBadge } from "@/components/ScoreBadge";
import { api, queryKeys } from "@/services/api";

export function EmployeeDetailPage({ id }: { id: string }) {
  const navigate = useNavigate();
  const employee = useQuery({ queryKey: queryKeys.employee(id), queryFn: () => api.getEmployee(id) });
  const evaluations = useQuery({
    queryKey: queryKeys.employeeEvaluations(id),
    queryFn: () => api.listEmployeeEvaluations(id),
  });

  const initials = (employee.data?.name ?? "")
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <div className="space-y-6">
      <Link
        to="/employees"
        className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 text-sm"
      >
        <ArrowLeft className="size-4" />
        Back to Employees
      </Link>

      {employee.isError ? (
        <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
          {employee.error instanceof Error ? employee.error.message : "Failed to load employee"}
        </div>
      ) : null}

      <Card className="p-6">
        {employee.isLoading ? (
          <Skeleton className="h-20 w-full" />
        ) : employee.data ? (
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-center gap-4">
              <span className="bg-primary/10 text-primary flex size-14 items-center justify-center rounded-full text-lg font-semibold">
                {initials}
              </span>
              <div>
                <h2 className="text-foreground text-lg font-semibold">{employee.data.name}</h2>
                <p className="text-muted-foreground text-sm">{employee.data.email}</p>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
                  <Badge variant="secondary">{employee.data.department}</Badge>
                  <span className="text-muted-foreground">{employee.data.job_title}</span>
                  <span className="text-muted-foreground">
                    · Added {new Date(employee.data.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" asChild>
                <Link to="/employees/$id/edit" params={{ id }}>
                  <Pencil className="size-4" />
                  Edit
                </Link>
              </Button>
              <Button asChild>
                <Link to="/employees/$id/evaluate" params={{ id }}>
                  <ClipboardList className="size-4" />
                  New Evaluation
                </Link>
              </Button>
            </div>
          </div>
        ) : null}
      </Card>

      <Card className="p-6">
        <h3 className="text-foreground font-semibold">Evaluation history</h3>
        {evaluations.isLoading ? (
          <Skeleton className="h-32 w-full" />
        ) : (evaluations.data ?? []).length === 0 ? (
          <EmptyState
            icon={ClipboardList}
            title="No evaluations yet"
            description="Run the first performance evaluation for this employee."
            action={
              <Button asChild>
                <Link to="/employees/$id/evaluate" params={{ id }}>
                  <ClipboardList className="size-4" />
                  New Evaluation
                </Link>
              </Button>
            }
          />
        ) : (
          <div className="border-border overflow-hidden rounded-lg border">
            <Table>
              <TableHeader className="bg-muted">
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Overall Score</TableHead>
                  <TableHead>Percentage</TableHead>
                  <TableHead>Created By</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {(evaluations.data ?? []).map((evaluation) => (
                  <TableRow
                    key={evaluation.id}
                    className="odd:bg-card even:bg-muted/40 cursor-pointer"
                    onClick={() =>
                      navigate({ to: "/evaluations/$id", params: { id: evaluation.id } })
                    }
                  >
                    <TableCell>
                      {new Date(evaluation.evaluation_date).toLocaleDateString()}
                    </TableCell>
                    <TableCell>
                      <ScoreBadge score={evaluation.overall_score} />
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {evaluation.overall_percentage?.toFixed(1)}%
                    </TableCell>
                    <TableCell>{evaluation.created_by}</TableCell>
                    <TableCell className="text-right" onClick={(e) => e.stopPropagation()}>
                      <Button variant="ghost" size="sm" asChild>
                        <Link to="/evaluations/$id" params={{ id: evaluation.id }}>
                          <Eye className="size-4" />
                          View
                        </Link>
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </Card>
    </div>
  );
}
