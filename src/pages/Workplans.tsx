import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, ClipboardList, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/context/AuthContext";
import { WorkplanTimeline } from "@/components/WorkplanTimeline";
import { api, queryKeys } from "@/services/api";
import type { Workplan, WorkplanInput, WorkplanTask } from "@/types";

function ReportDraft({ workplan }: { workplan: Workplan }) {
  const queryClient = useQueryClient();
  const draftKey = `wps-report-draft-${workplan.id}`;
  const [summary, setSummary] = useState("");
  const [completedTasks, setCompletedTasks] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(draftKey);
      if (!saved) return;
      const draft = JSON.parse(saved) as { summary?: string; completedTasks?: string[] };
      setSummary(draft.summary ?? "");
      setCompletedTasks(draft.completedTasks ?? []);
    } catch (draftError) {
      console.error("Could not load the saved report draft.", draftError);
      window.localStorage.removeItem(draftKey);
    }
  }, [draftKey]);

  useEffect(() => {
    window.localStorage.setItem(draftKey, JSON.stringify({ summary, completedTasks }));
  }, [draftKey, summary, completedTasks]);

  const submitReport = useMutation({
    mutationFn: () =>
      api.submitReport({
        workplan_id: workplan.id,
        summary,
        completed_tasks: completedTasks,
      }),
    onSuccess: () => {
      window.localStorage.removeItem(draftKey);
      void queryClient.invalidateQueries({ queryKey: queryKeys.workplans });
    },
  });

  function toggleTask(task: string) {
    setCompletedTasks((current) =>
      current.includes(task) ? current.filter((value) => value !== task) : [...current, task],
    );
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    try {
      await submitReport.mutateAsync();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Report submission failed");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-4 space-y-3 border-t pt-4">
      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">Tasks completed</legend>
        {workplan.tasks.map((task) => (
          <label key={task.title} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={completedTasks.includes(task.title)}
              onChange={() => toggleTask(task.title)}
            />
            {task.title}
          </label>
        ))}
      </fieldset>
      <div className="space-y-1.5">
        <Label htmlFor={`summary-${workplan.id}`}>Report summary</Label>
        <Textarea
          id={`summary-${workplan.id}`}
          value={summary}
          onChange={(event) => setSummary(event.target.value)}
          minLength={10}
          maxLength={5000}
          required
          placeholder="Describe outcomes, evidence, and any blockers."
        />
        <p className="text-muted-foreground text-xs">Your draft is saved on this device.</p>
      </div>
      <div className="mt-4">
        <WorkplanTimeline tasks={workplan.tasks} />
      </div>
      {error || submitReport.error ? (
        <p className="text-destructive text-sm" role="alert">
          {error ?? submitReport.error?.message}
        </p>
      ) : null}
      <Button type="submit" size="sm" disabled={submitReport.isPending}>
        {submitReport.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
        Submit report
      </Button>
    </form>
  );
}

export function WorkplansPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const employees = useQuery({ queryKey: queryKeys.employees, queryFn: api.listEmployees });
  const workplans = useQuery({ queryKey: queryKeys.workplans, queryFn: () => api.listWorkplans() });
  const [error, setError] = useState<string | null>(null);
  const employeeOptions = useMemo(() => {
    const availableEmployees = employees.data ?? [];
    return user?.role === "employee"
      ? availableEmployees.filter((employee) => employee.email === user.email)
      : availableEmployees;
  }, [employees.data, user?.email, user?.role]);
  const [employeeId, setEmployeeId] = useState("");
  const [taskRows, setTaskRows] = useState<WorkplanTask[]>([
    { title: "", owner_role: "employee", status: "Not Started" },
  ]);

  useEffect(() => {
    if (!employeeId && employeeOptions.length > 0) setEmployeeId(employeeOptions[0]!.id);
  }, [employeeId, employeeOptions]);

  const createWorkplan = useMutation({
    mutationFn: (input: WorkplanInput) => api.createWorkplan(input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.workplans }),
  });

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const formElement = event.currentTarget;
    const formData = new FormData(formElement);
    const tasks = taskRows
      .filter((task) => task.title.trim())
      .map((task) => ({ ...task, title: task.title.trim() }));
    if (tasks.length === 0) {
      setError("Add at least one planned task.");
      return;
    }
    try {
      await createWorkplan.mutateAsync({
        employee_id: Number(employeeId.replace(/\D/g, "")),
        title: String(formData.get("title") ?? "").trim(),
        period: String(formData.get("period") ?? "").trim(),
        tasks,
      });
      formElement.reset();
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Workplan creation failed");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-foreground text-lg font-semibold">Workplans and reports</h2>
        <p className="text-muted-foreground text-sm">
          Set the planned tasks, then submit an evidence-based completion report.
        </p>
      </div>

      {user?.role !== "employee" ? (
        <Card className="p-6">
          <h3 className="font-semibold">Create a workplan</h3>
          {employees.isError ? (
            <p className="text-destructive mt-3 text-sm" role="alert">
              {employees.error.message}
            </p>
          ) : employeeOptions.length === 0 ? (
            <p className="text-muted-foreground mt-3 text-sm">
              An approved employee profile is needed before a workplan can be created.
            </p>
          ) : (
            <form onSubmit={handleCreate} className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="plan-employee">Employee</Label>
                <select
                  id="plan-employee"
                  value={employeeId}
                  onChange={(event) => setEmployeeId(event.target.value)}
                  className="border-input bg-background focus-visible:ring-ring h-9 w-full rounded-md border px-3 text-sm"
                >
                  {employeeOptions.map((employee) => (
                    <option key={employee.id} value={employee.id}>
                      {employee.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="plan-period">Period</Label>
                <Input
                  id="plan-period"
                  name="period"
                  required
                  minLength={3}
                  maxLength={40}
                  placeholder="2026 Q4"
                />
              </div>
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="plan-title">Workplan title</Label>
                <Input id="plan-title" name="title" required minLength={3} maxLength={160} />
              </div>
              <div className="space-y-3 sm:col-span-2">
                <div className="flex items-center justify-between">
                  <Label>Structured tasks</Label>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      setTaskRows((rows) => [
                        ...rows,
                        { title: "", owner_role: "employee", status: "Not Started" },
                      ])
                    }
                  >
                    Add task
                  </Button>
                </div>
                {taskRows.map((task, index) => (
                  <div key={index} className="grid gap-2 rounded-md border p-3 sm:grid-cols-3">
                    <Input
                      value={task.title}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index ? { ...row, title: event.target.value } : row,
                          ),
                        )
                      }
                      placeholder="Task title"
                      required
                    />
                    <select
                      value={task.owner_role}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index
                              ? {
                                  ...row,
                                  owner_role: event.target.value as WorkplanTask["owner_role"],
                                }
                              : row,
                          ),
                        )
                      }
                      className="border-input bg-background h-9 rounded-md border px-2 text-sm"
                    >
                      <option value="employee">Employee</option>
                      <option value="supervisor">Supervisor</option>
                      <option value="hr">HR</option>
                    </select>
                    <select
                      value={task.status}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index
                              ? { ...row, status: event.target.value as WorkplanTask["status"] }
                              : row,
                          ),
                        )
                      }
                      className="border-input bg-background h-9 rounded-md border px-2 text-sm"
                    >
                      <option>Not Started</option>
                      <option>In Progress</option>
                      <option>Complete</option>
                      <option>Blocked</option>
                    </select>
                    <Input
                      type="date"
                      value={task.start_date ?? ""}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index ? { ...row, start_date: event.target.value } : row,
                          ),
                        )
                      }
                    />
                    <Input
                      type="date"
                      value={task.due_date ?? ""}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index ? { ...row, due_date: event.target.value } : row,
                          ),
                        )
                      }
                    />
                    <Input
                      value={task.kpi ?? ""}
                      onChange={(event) =>
                        setTaskRows((rows) =>
                          rows.map((row, rowIndex) =>
                            rowIndex === index ? { ...row, kpi: event.target.value } : row,
                          ),
                        )
                      }
                      placeholder="KPI"
                    />
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() =>
                        setTaskRows((rows) => rows.filter((_, rowIndex) => rowIndex !== index))
                      }
                    >
                      Delete
                    </Button>
                  </div>
                ))}
              </div>
              {error || createWorkplan.error ? (
                <p className="text-destructive text-sm sm:col-span-2" role="alert">
                  {error ?? createWorkplan.error?.message}
                </p>
              ) : null}
              <Button
                type="submit"
                className="sm:col-span-2"
                disabled={createWorkplan.isPending || !employeeId}
              >
                {createWorkplan.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
                Create workplan
              </Button>
            </form>
          )}
        </Card>
      ) : null}

      <div className="space-y-3">
        <h3 className="font-semibold">Current workplans</h3>
        {workplans.isError ? (
          <p className="text-destructive text-sm" role="alert">
            {workplans.error.message}
          </p>
        ) : workplans.isLoading ? (
          <Card className="flex items-center gap-2 p-6 text-sm">
            <Loader2 className="size-4 animate-spin" /> Loading workplans…
          </Card>
        ) : (workplans.data ?? []).length === 0 ? (
          <Card className="flex items-center gap-3 p-6">
            <ClipboardList className="text-primary size-5" />
            <p className="text-muted-foreground text-sm">No workplans have been created yet.</p>
          </Card>
        ) : (
          workplans.data?.map((workplan) => (
            <Card key={workplan.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h4 className="font-semibold">{workplan.title}</h4>
                  <p className="text-muted-foreground text-sm">
                    {workplan.employee_name} · {workplan.period}
                  </p>
                </div>
                {workplan.report ? (
                  <span className="bg-success/10 text-foreground rounded-full px-3 py-1 text-sm font-medium">
                    Self-reported {workplan.report.self_reported_percentage.toFixed(0)}%
                  </span>
                ) : (
                  <span className="bg-muted text-muted-foreground rounded-full px-3 py-1 text-sm">
                    Report pending
                  </span>
                )}
              </div>
              {workplan.report ? (
                <p className="text-muted-foreground mt-3 text-sm">{workplan.report.summary}</p>
              ) : (
                <ReportDraft workplan={workplan} />
              )}
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
