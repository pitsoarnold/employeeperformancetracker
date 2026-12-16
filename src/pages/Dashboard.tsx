import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { BarChart3, ClipboardList, Gauge, UserPlus, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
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
import { StatCard } from "@/components/StatCard";
import { AccountManagement } from "@/components/AccountManagement";
import { PerformanceOverview } from "@/components/PerformanceOverview";
import { useAuth } from "@/context/AuthContext";
import { api, queryKeys } from "@/services/api";

export function DashboardPage() {
  const { user } = useAuth();
  const summary = useQuery({ queryKey: queryKeys.dashboard, queryFn: api.getDashboardSummary });
  const employees = useQuery({ queryKey: queryKeys.employees, queryFn: api.listEmployees });
  const pending = useQuery({
    queryKey: queryKeys.workflowPending,
    queryFn: api.getPendingWorkflow,
  });
  const myPayslips = useQuery({
    queryKey: queryKeys.myPayslips,
    queryFn: api.getMyPayslips,
    enabled: user?.role === "employee",
  });

  const recent = (employees.data ?? []).slice(0, 5);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-foreground text-lg font-semibold">Performance overview</h2>
          <p className="text-muted-foreground text-sm">
            Team-wide evaluation activity and average scores.
          </p>
        </div>
        <div className="flex gap-2">
          {user?.role === "admin" || user?.role === "hr" ? (
            <Button asChild>
              <Link to="/employees/new">
                <UserPlus className="size-4" />
                Add Employee
              </Link>
            </Button>
          ) : null}
          {user?.role === "admin" || user?.role === "hr" || user?.role === "supervisor" ? (
            <Button variant="outline" asChild>
              <Link to="/employees">
                <ClipboardList className="size-4" />
                Start Evaluation
              </Link>
            </Button>
          ) : null}
        </div>
      </div>

      {summary.isError ? (
        <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
          {summary.error instanceof Error ? summary.error.message : "Failed to load summary"}
        </div>
      ) : null}

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard
          label="Total Employees"
          value={summary.data?.total_employees ?? 0}
          icon={Users}
          loading={summary.isLoading}
        />
        <StatCard
          label="Average Overall Score"
          value={(summary.data?.average_score ?? 0).toFixed(1)}
          hint="Scale of 1 to 5"
          icon={Gauge}
          loading={summary.isLoading}
        />
        <StatCard
          label="Total Evaluations"
          value={summary.data?.evaluation_count ?? 0}
          icon={ClipboardList}
          loading={summary.isLoading}
        />
      </div>

      {user?.role === "admin" || user?.role === "hr" ? (
        <Card className="p-6">
          <h3 className="text-foreground font-semibold">Average score by department</h3>
          {summary.isLoading ? (
            <Skeleton className="h-64 w-full" />
          ) : (summary.data?.department_breakdown ?? []).length === 0 ? (
            <EmptyState
              icon={BarChart3}
              title="No department data yet"
              description="Complete evaluations to see departmental averages here."
            />
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.data?.department_breakdown ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                  <XAxis
                    dataKey="department"
                    tick={{ fontSize: 12 }}
                    stroke="var(--muted-foreground)"
                  />
                  <YAxis domain={[0, 5]} tick={{ fontSize: 12 }} stroke="var(--muted-foreground)" />
                  <Tooltip
                    contentStyle={{
                      background: "var(--card)",
                      border: "1px solid var(--border)",
                      borderRadius: "0.5rem",
                      fontSize: "0.8rem",
                    }}
                    formatter={(value: number) => [value.toFixed(2), "Average score"]}
                  />
                  <Bar dataKey="average_score" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      ) : null}

      <Card className="p-4">
        <p className="text-sm">
          {user?.role === "employee"
            ? "Pending my self-evaluation"
            : user?.role === "supervisor"
              ? "Pending my review"
              : "Pending HR finalization"}
          : <span className="font-semibold">{pending.data?.length ?? 0}</span>
        </p>
        {user?.role === "employee" ? (
          <Button variant="link" className="px-0" asChild>
            <Link to="/evaluations/workflow">View my evaluations</Link>
          </Button>
        ) : null}
      </Card>

      {user?.role === "employee" ? (
        <Card className="p-4">
          <h3 className="font-semibold">My payslips</h3>
          {(myPayslips.data ?? []).length === 0 ? (
            <p className="text-muted-foreground mt-1 text-sm">No payslips available yet.</p>
          ) : (
            <ul className="mt-2 space-y-1 text-sm">
              {(myPayslips.data ?? []).map((payslip) => (
                <li key={payslip.item.id}>
                  {payslip.period} — Net LSL {payslip.item.net_pay.toLocaleString()}
                </li>
              ))}
            </ul>
          )}
        </Card>
      ) : null}

      <Card className="p-6">
        <div className="flex items-center justify-between">
          <h3 className="text-foreground font-semibold">Recent employees</h3>
          <Button variant="ghost" size="sm" asChild>
            <Link to="/employees">View all</Link>
          </Button>
        </div>
        {employees.isLoading ? (
          <Skeleton className="h-32 w-full" />
        ) : recent.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No employees yet"
            description="Add your first employee to start tracking performance."
            action={
              <Button asChild>
                <Link to="/employees/new">
                  <UserPlus className="size-4" />
                  Add Employee
                </Link>
              </Button>
            }
          />
        ) : (
          <div className="border-border overflow-hidden rounded-lg border">
            <Table>
              <TableHeader className="bg-muted">
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Department</TableHead>
                  <TableHead>Job Title</TableHead>
                  <TableHead>Latest Score</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {recent.map((employee) => (
                  <TableRow key={employee.id} className="odd:bg-card even:bg-muted/40">
                    <TableCell className="font-medium">
                      <Link
                        to="/employees/$id"
                        params={{ id: employee.id }}
                        className="hover:text-primary"
                      >
                        {employee.name}
                      </Link>
                    </TableCell>
                    <TableCell>{employee.department}</TableCell>
                    <TableCell>{employee.job_title}</TableCell>
                    <TableCell>
                      <ScoreBadge score={employee.latest_score ?? null} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </Card>

      {user?.role === "admin" || user?.role === "supervisor" ? <PerformanceOverview /> : null}
      {user?.role === "admin" ? <AccountManagement /> : null}
    </div>
  );
}
