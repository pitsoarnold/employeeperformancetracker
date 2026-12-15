import type { WorkplanTask } from "@/types";

const STATUS_COLORS: Record<WorkplanTask["status"], string> = {
  Complete: "bg-green-500",
  "In Progress": "bg-blue-500",
  "Not Started": "bg-amber-500",
  Blocked: "bg-red-500",
};

export function WorkplanTimeline({ tasks }: { tasks: WorkplanTask[] }) {
  const sorted = [...tasks].sort((left, right) =>
    (left.due_date ?? "9999-12-31").localeCompare(right.due_date ?? "9999-12-31"),
  );
  return (
    <ol className="space-y-2">
      {sorted.map((task) => (
        <li key={task.title} className="flex items-start gap-3 text-sm">
          <span className={`mt-1 size-2 shrink-0 rounded-full ${STATUS_COLORS[task.status]}`} />
          <div>
            <p className="font-medium">{task.title}</p>
            <p className="text-muted-foreground text-xs">
              {task.status}
              {task.due_date ? ` · Due ${new Date(task.due_date).toLocaleDateString()}` : ""}
              {task.kpi ? ` · KPI: ${task.kpi}` : ""}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
