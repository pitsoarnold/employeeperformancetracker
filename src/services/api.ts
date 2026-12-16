import { API_BASE_URL, TOKEN_KEY, USE_MOCK } from "@/config";
import type {
  DashboardSummary,
  Account,
  Employee,
  EmployeeInput,
  Evaluation,
  EvaluationInput,
  EvaluationStageSubmission,
  EvaluationWorkflowItem,
  Feedback,
  FeedbackAggregate,
  RaciMatrix,
  RaciRow,
  RaciStage,
  IncentiveResult,
  Settings,
  LoginResponse,
  PerformanceOverview,
  Report,
  ReportInput,
  RegisterInput,
  Workplan,
  WorkplanInput,
  PayrollRun,
  Payslip,
  SyncStatus,
  SyncLog,
  SyncSummary,
  AssistantReply,
  AssistantSuggestions,
} from "@/types";
import * as mock from "./mock";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown; raw?: boolean } = {},
): Promise<T> {
  const { method = "GET", body, raw = false } = options;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let response: Response;
  try {
    const init: RequestInit = { method, headers };
    if (body !== undefined) init.body = JSON.stringify(body);
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError("Unable to reach the server. Please check your connection.", 0);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = (await response.clone().json()) as {
        message?: string;
        error?: string;
        detail?: string;
      };
      message = data.message ?? data.error ?? data.detail ?? message;
    } catch {
      /* ignore non-JSON errors */
    }
    throw new ApiError(message, response.status);
  }

  if (raw) return (await response.blob()) as T;
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/**
 * 360 workflow endpoints require a live backend — they persist real
 * state transitions and cannot be simulated. If USE_MOCK is on, throw a
 * clear error rather than silently returning stale data.
 */
function requireBackend(): void {
  if (USE_MOCK) {
    throw new ApiError(
      "The 360 evaluation workflow requires a running backend. Set USE_MOCK = false in src/config.",
      0,
    );
  }
}

export const api = {
  login: async (email: string, password: string) => {
    if (USE_MOCK) return mock.login(email);
    const response = await request<{
      access_token: string;
      token_type: string;
      user: LoginResponse["user"];
    }>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    return { token: response.access_token, user: response.user };
  },

  register: (input: RegisterInput) =>
    request<{ message: string }>("/auth/register", { method: "POST", body: input }),

  requestPasswordReset: (email: string) =>
    request<{ message: string }>("/auth/forgot-password", {
      method: "POST",
      body: { email },
    }),

  listAccounts: () => request<Account[]>("/auth/accounts"),

  createAccount: (input: RegisterInput & { role: string }) =>
    request<Account>("/auth/accounts", { method: "POST", body: input }),

  approveAccount: (id: string) =>
    request<Account>(`/auth/accounts/${id}/approve`, { method: "POST" }),

  resetAccountPassword: (id: string, password: string) =>
    request<Account>(`/auth/accounts/${id}/reset-password`, {
      method: "POST",
      body: { password },
    }),

  listWorkplans: (employeeId?: number) =>
    USE_MOCK
      ? mock.listWorkplans(employeeId)
      : request<Workplan[]>(`/workplans${employeeId ? `?employee_id=${employeeId}` : ""}`),

  createWorkplan: (input: WorkplanInput) =>
    USE_MOCK
      ? mock.createWorkplan(input)
      : request<Workplan>("/workplans", { method: "POST", body: input }),

  submitReport: (input: ReportInput) =>
    USE_MOCK
      ? mock.submitReport(input)
      : request<Report>("/reports", { method: "POST", body: input }),

  getPerformanceOverview: () =>
    USE_MOCK
      ? mock.getPerformanceOverview()
      : request<PerformanceOverview[]>("/performance/overview"),

  listEmployees: () => (USE_MOCK ? mock.listEmployees() : request<Employee[]>("/employees")),

  getEmployee: (id: string) =>
    USE_MOCK ? mock.getEmployee(id) : request<Employee>(`/employees/${id}`),

  createEmployee: (input: EmployeeInput) =>
    USE_MOCK
      ? mock.createEmployee(input)
      : request<Employee>("/employees", { method: "POST", body: input }),

  updateEmployee: (id: string, input: EmployeeInput) =>
    USE_MOCK
      ? mock.updateEmployee(id, input)
      : request<Employee>(`/employees/${id}`, { method: "PUT", body: input }),

  deleteEmployee: (id: string) =>
    USE_MOCK ? mock.deleteEmployee(id) : request<void>(`/employees/${id}`, { method: "DELETE" }),

  listEmployeeEvaluations: (id: string) =>
    USE_MOCK
      ? mock.listEmployeeEvaluations(id)
      : request<Evaluation[]>(`/employees/${id}/evaluations`),

  getEvaluation: (id: string) =>
    USE_MOCK ? mock.getEvaluation(id) : request<Evaluation>(`/evaluations/${id}`),

  createEvaluation: (input: EvaluationInput) =>
    USE_MOCK
      ? mock.createEvaluation(input)
      : request<Evaluation>("/evaluations", { method: "POST", body: input }),

  getDashboardSummary: () =>
    USE_MOCK ? mock.getDashboardSummary() : request<DashboardSummary>("/dashboard/summary"),

  downloadReport: async (evaluationId: string) => {
    const blob = await request<Blob>(`/reports/${evaluationId}`, { raw: true });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `evaluation-${evaluationId}.pdf`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },

  // ---------- 360 Evaluation Workflow ----------

  /** Employee submits their self-evaluation. Draft → Pending Supervisor. */
  submitSelfEvaluation: (evaluationId: string, body: EvaluationStageSubmission) => {
    requireBackend();
    return request<Evaluation>(`/evaluations/${evaluationId}/submit-self`, {
      method: "POST",
      body,
    });
  },

  /** Supervisor submits their review. Pending Supervisor → Pending HR. */
  submitSupervisorEvaluation: (evaluationId: string, body: EvaluationStageSubmission) => {
    requireBackend();
    return request<Evaluation>(`/evaluations/${evaluationId}/submit-supervisor`, {
      method: "POST",
      body,
    });
  },

  /** HR finalizes. Pending HR → Completed. */
  finalizeEvaluation: (evaluationId: string, body: EvaluationStageSubmission) => {
    requireBackend();
    return request<Evaluation>(`/evaluations/${evaluationId}/finalize`, {
      method: "POST",
      body,
    });
  },

  /** All feedback rows for one evaluation (Self + Supervisor + HR). */
  getEvaluationFeedback: (evaluationId: string) => {
    requireBackend();
    return request<Feedback[]>(`/evaluations/${evaluationId}/feedback`);
  },

  /** Role-aware pending queue. Employee sees drafts; supervisor sees pending-supervisor; HR sees pending-HR. */
  getPendingWorkflow: () => {
    requireBackend();
    return request<EvaluationWorkflowItem[]>("/evaluations/workflow/pending");
  },

  /** HR-only aggregate view across all feedback. */
  getFeedbackAggregate: () => {
    requireBackend();
    return request<FeedbackAggregate[]>("/feedback/aggregate");
  },

  getRaci: () => request<RaciMatrix>("/raci"),
  getRaciForStage: (stage: RaciStage) => request<RaciRow[]>(`/raci/${stage}`),
  getIncentive: (evaluationId: string) =>
    request<IncentiveResult>(`/evaluations/${evaluationId}/incentive`),
  getSettings: () => request<Settings>("/settings"),
  updateSettings: (settings: Settings) =>
    request<Settings>("/settings", { method: "PUT", body: settings }),
  listPayrollRuns: () => request<PayrollRun[]>("/payroll/runs"),
  generatePayrollRun: (period: string) =>
    request<PayrollRun>("/payroll/runs", { method: "POST", body: { period } }),
  getPayrollRun: (id: number) => request<PayrollRun>(`/payroll/runs/${id}`),
  processPayrollRun: (id: number) =>
    request<PayrollRun>(`/payroll/runs/${id}/process`, { method: "POST" }),
  markPayrollRunPaid: (id: number) =>
    request<PayrollRun>(`/payroll/runs/${id}/mark-paid`, { method: "POST" }),
  getMyPayslips: () => request<Payslip[]>("/payroll/my-payslips"),
  getPayslip: (itemId: number) => request<Payslip>(`/payroll/items/${itemId}/payslip`),
  downloadPayrollCsv: async (runId: number) => {
    const blob = await request<Blob>(`/payroll/runs/${runId}/export.csv`, { raw: true });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `payroll-run-${runId}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
  getSyncStatus: () => request<SyncStatus>("/sync/status"),
  runSyncNow: () => request<SyncSummary>("/sync/now", { method: "POST" }),
  listSyncLogs: () => request<SyncLog[]>("/sync/logs"),
  askAssistant: (message: string, history?: { role: "user" | "assistant"; content: string }[]) =>
    request<AssistantReply>("/assistant/chat", { method: "POST", body: { message, history } }),
  getAssistantSuggestions: () => request<AssistantSuggestions>("/assistant/suggestions"),
};

export const queryKeys = {
  employees: ["employees"] as const,
  employee: (id: string) => ["employees", id] as const,
  employeeEvaluations: (id: string) => ["employees", id, "evaluations"] as const,
  evaluation: (id: string) => ["evaluations", id] as const,
  evaluationFeedback: (id: string) => ["evaluations", id, "feedback"] as const,
  dashboard: ["dashboard", "summary"] as const,
  workplans: ["workplans"] as const,
  performance: ["performance", "overview"] as const,
  workflowPending: ["evaluations", "workflow", "pending"] as const,
  feedbackAggregate: ["feedback", "aggregate"] as const,
  raci: ["raci"] as const,
  raciStage: (stage: RaciStage) => ["raci", stage] as const,
  incentive: (id: string) => ["evaluations", id, "incentive"] as const,
  payrollRuns: ["payroll", "runs"] as const,
  payrollRun: (id: number) => ["payroll", "runs", id] as const,
  myPayslips: ["payroll", "my-payslips"] as const,
  syncStatus: ["sync", "status"] as const,
  syncLogs: ["sync", "logs"] as const,
  assistantSuggestions: ["assistant", "suggestions"] as const,
};
