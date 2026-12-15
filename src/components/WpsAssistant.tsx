import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bot, Send, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, queryKeys } from "@/services/api";

interface Message {
  id: number;
  role: "assistant" | "user";
  text: string;
}

function makeAnswer(
  question: string,
  employeeId: number | null,
  workplans: Awaited<ReturnType<typeof api.listWorkplans>> | undefined,
  performance: Awaited<ReturnType<typeof api.getPerformanceOverview>> | undefined,
) {
  const normalized = question.toLowerCase();
  const employee = performance?.find((item) => item.employee_id === employeeId);
  const plan = workplans?.find((item) => item.employee_id === employeeId && item.report);

  if (normalized.includes("summar") || normalized.includes("report")) {
    if (!plan?.report) {
      return "I couldn't find a submitted report for that employee yet. Once the employee submits their report, I can summarize the completed work and completion percentage.";
    }
    const remaining = plan.tasks
      .filter((task) => !plan.report?.completed_tasks.includes(task.title))
      .map((task) => task.title);
    return `${plan.employee_name} completed ${plan.report.completed_tasks.length} of ${plan.tasks.length} planned tasks (${plan.report.self_reported_percentage.toFixed(0)}%). ${plan.report.summary}${remaining.length ? ` Remaining tasks: ${remaining.join("; ")}.` : " All planned tasks are complete."}`;
  }

  if (
    normalized.includes("improv") ||
    normalized.includes("score") ||
    normalized.includes("performance")
  ) {
    if (
      !employee ||
      (employee.self_reported_percentage === null && employee.supervisor_score === null)
    ) {
      return "Start with a clear workplan, submit a report with evidence against each task, and ask your supervisor for specific feedback. Your Performance Index appears once both a report and an HR score are available.";
    }
    const self = employee.self_reported_percentage;
    const supervisor = employee.supervisor_score;
    const weakest =
      self === null
        ? "self-reported completion"
        : supervisor === null
          ? "the supervisor review"
          : self <= supervisor
            ? "self-reported completion"
            : "the supervisor review";
    return `${employee.employee_name}'s ${weakest} is the clearest area to discuss. Break remaining work into measurable milestones, record evidence and blockers in the report, and agree on one specific improvement with the supervisor. Current values: self-reported ${self === null ? "not submitted" : `${self.toFixed(0)}%`}; supervisor score ${supervisor === null ? "not scored" : `${supervisor.toFixed(0)}%`}.`;
  }

  return 'I can help with two things: ask "How do I improve my score?" for coaching, or "Summarize this employee\'s report" for a local summary of submitted work.';
}

export function WpsAssistant() {
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 0,
      role: "assistant",
      text: "Hello! I’m your offline WPS coach. Ask how to improve a score or summarize a submitted report.",
    },
  ]);
  const workplans = useQuery({
    queryKey: queryKeys.workplans,
    queryFn: () => api.listWorkplans(),
    enabled: open,
  });
  const performance = useQuery({
    queryKey: queryKeys.performance,
    queryFn: api.getPerformanceOverview,
    enabled: open,
  });

  function ask(value: string) {
    const trimmed = value.trim();
    if (!trimmed) return;
    const answer = makeAnswer(trimmed, selectedEmployeeId, workplans.data, performance.data);
    setMessages((current) => [
      ...current,
      { id: Date.now(), role: "user", text: trimmed },
      { id: Date.now() + 1, role: "assistant", text: answer },
    ]);
    setQuestion("");
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    ask(question);
  }

  const employees = (performance.data ?? []).filter((item) =>
    workplans.data?.some((plan) => plan.employee_id === item.employee_id),
  );

  return (
    <div className="fixed right-4 bottom-4 z-50 flex flex-col items-end gap-3">
      {open ? (
        <section
          id="wps-assistant-panel"
          aria-labelledby="wps-assistant-title"
          className="bg-card border-border flex max-h-[min(34rem,calc(100dvh-7rem))] w-[min(24rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-xl border shadow-xl"
        >
          <header className="bg-primary text-primary-foreground flex items-center gap-3 px-4 py-3">
            <span className="bg-primary-foreground/15 flex size-9 items-center justify-center rounded-full">
              <Bot className="size-5" aria-hidden="true" />
            </span>
            <div>
              <h2 id="wps-assistant-title" className="font-semibold">
                WPS AI Assistant
              </h2>
              <p className="text-primary-foreground/80 text-xs">Local performance coach</p>
            </div>
          </header>
          <div
            className="space-y-3 overflow-y-auto p-4"
            role="log"
            aria-live="polite"
            aria-relevant="additions"
          >
            {messages.map((message) => (
              <p
                key={message.id}
                className={
                  message.role === "user"
                    ? "bg-primary text-primary-foreground ml-8 rounded-lg px-3 py-2 text-sm"
                    : "bg-muted text-foreground mr-5 rounded-lg px-3 py-2 text-sm"
                }
              >
                {message.text}
              </p>
            ))}
            {workplans.isError || performance.isError ? (
              <p className="text-destructive text-xs" role="status">
                I can answer general coaching questions, but employee data is currently unavailable.
              </p>
            ) : null}
          </div>
          <div className="border-border space-y-3 border-t p-3">
            {employees.length > 0 ? (
              <label className="sr-only" htmlFor="assistant-employee">
                Employee for report summary
              </label>
            ) : null}
            {employees.length > 0 ? (
              <select
                id="assistant-employee"
                value={selectedEmployeeId ?? ""}
                onChange={(event) =>
                  setSelectedEmployeeId(event.target.value ? Number(event.target.value) : null)
                }
                className="border-input bg-background h-9 w-full rounded-md border px-3 text-sm"
              >
                <option value="">Select an employee</option>
                {employees.map((employee) => (
                  <option key={employee.employee_id} value={employee.employee_id}>
                    {employee.employee_name}
                  </option>
                ))}
              </select>
            ) : null}
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => ask("How do I improve my score?")}
              >
                <Sparkles className="size-3.5" /> Improve my score
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => ask("Summarize this employee's report")}
              >
                Summarize report
              </Button>
            </div>
            <form onSubmit={handleSubmit} className="flex gap-2">
              <label className="sr-only" htmlFor="assistant-question">
                Ask WPS Assistant
              </label>
              <Input
                id="assistant-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask a workplan question…"
                autoComplete="off"
              />
              <Button
                type="submit"
                size="icon"
                aria-label="Send message"
                disabled={!question.trim()}
              >
                <Send className="size-4" aria-hidden="true" />
              </Button>
            </form>
          </div>
        </section>
      ) : null}
      <Button
        type="button"
        className="h-12 rounded-full px-5 shadow-lg"
        aria-expanded={open}
        aria-controls="wps-assistant-panel"
        onClick={() => setOpen((current) => !current)}
      >
        <Bot className="size-5" aria-hidden="true" />
        WPS AI Assistant
      </Button>
    </div>
  );
}
