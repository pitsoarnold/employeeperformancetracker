export interface User {
  id: string;
  name: string;
  email: string;
  role: "admin" | "supervisor" | "employee" | string;
}

export interface Account {
  id: string;
  name: string;
  email: string;
  role: User["role"];
  is_approved: boolean;
  is_active: boolean;
  password_reset_requested: boolean;
  department: string | null;
  job_title: string | null;
}

export interface RegisterInput {
  name: string;
  email: string;
  password: string;
  department: string;
  job_title: string;
}

export type WorkplanTaskStatus = "Not Started" | "In Progress" | "Complete" | "Blocked";

export interface WorkplanTask {
  title: string;
  owner_role: "employee" | "supervisor" | "hr";
  start_date?: string | null;
  due_date?: string | null;
  status: WorkplanTaskStatus;
  kpi?: string | null;
  action?: string | null;
  challenge?: string | null;
  resolution?: string | null;
}

export interface WorkplanInput {
  employee_id: number;
  title: string;
  period: string;
  tasks: WorkplanTask[];
}

export interface ReportInput {
  workplan_id: number;
  summary: string;
  completed_tasks: string[];
}

export interface Report {
  id: number;
  workplan_id: number;
  summary: string;
  completed_tasks: string[];
  self_reported_percentage: number;
  submitted_at: string;
}

export interface Workplan {
  id: number;
  employee_id: number;
  employee_name: string;
  title: string;
  period: string;
  tasks: WorkplanTask[];
  created_at: string;
  report: Report | null;
}

export interface PerformanceOverview {
  employee_id: number;
  employee_name: string;
  department: string;
  workplan_id: number | null;
  workplan_title: string | null;
  self_reported_percentage: number | null;
  supervisor_score: number | null;
  performance_index: number | null;
}

export interface LoginResponse {
  token: string;
  user: User;
}

export interface Employee {
  id: string;
  name: string;
  email: string;
  department: string;
  job_title: string;
  created_at: string;
  updated_at: string;
  latest_score?: number | null | undefined;
  branch?: string | null;
  supervisor_id?: number | null;
  base_salary?: number;
  bank_account?: string | null;
  tax_number?: string | null;
  pension_rate?: number;
}

export interface DimensionScore {
  id: string;
  evaluation_id: string;
  dimension_name: string;
  score: number;
  comment?: string | undefined;
  weight: number;
}

// ---------- 360 Evaluation Workflow ----------

export type EvaluationStage = "Draft" | "Pending Supervisor" | "Pending HR" | "Completed";

/**
 * A single dimension score inside a stage submission.
 * Mirrors backend DimensionScoreCreate — no persistent id/evaluation_id because
 * stage ratings are stored as JSON on the Evaluation row, not as rows in
 * dimension_scores.
 */
export interface DimensionRating {
  dimension_name: string;
  score: number;
  comment?: string | undefined;
  weight: number;
}

/**
 * Body for submit-self / submit-supervisor / finalize.
 * Matches backend EvaluationStageSubmit.
 */
export interface EvaluationStageSubmission {
  dimensions: DimensionRating[];
  overall_comment?: string | undefined;
}

export interface Evaluation {
  id: string;
  employee_id: string;
  employee_name?: string | undefined;
  evaluation_date: string;
  overall_score: number;
  overall_percentage: number;
  overall_comment?: string | undefined;
  dimensions: DimensionScore[];
  created_by: string;
  created_at: string;
  // 360 workflow fields (returned by backend EvaluationOut)
  status: EvaluationStage;
  supervisor_id?: number | null | undefined;
  employee_self_rating?: DimensionRating[] | null | undefined;
  supervisor_rating?: DimensionRating[] | null | undefined;
  hr_final_rating?: DimensionRating[] | null | undefined;
}

export type FeedbackRelationship = "Self" | "Supervisor" | "HR";

/**
 * Matches backend FeedbackOut.
 * The Python attribute is reviewer_relationship, but the API exposes it as
 * `relationship` (via pydantic validation_alias).
 */
export interface Feedback {
  id: number;
  evaluation_id: number;
  reviewer_id: number;
  relationship: FeedbackRelationship;
  ratings: DimensionRating[];
  comment?: string | null | undefined;
  submitted_at: string;
}

export interface FeedbackAggregate {
  relationship: FeedbackRelationship;
  average_score: number;
  response_count: number;
}

export type RaciCode = "R" | "A" | "C" | "I";
export type RaciStage =
  "workplan" | "report" | "self_eval" | "supervisor_eval" | "hr_finalize" | "incentive";
export interface RaciRow {
  role: string;
  code: RaciCode | null;
  responsibility: string;
}
export type RaciMatrix = Record<RaciStage, RaciRow[]>;

export interface EvaluationWorkflowItem {
  id: number;
  employee_id: number;
  employee_name: string;
  evaluation_date: string;
  status: EvaluationStage;
}

export interface IncentiveResult {
  performance_percentage: number;
  bonus_percentage: number;
  eligible: boolean;
  band: string;
  explanation: string;
}

export interface DashboardSummary {
  total_employees: number;
  average_score: number;
  evaluation_count: number;
  department_breakdown: {
    department: string;
    average_score: number;
    employee_count: number;
  }[];
}

export interface EmployeeInput {
  name: string;
  email: string;
  department: string;
  job_title: string;
  branch?: string | null;
  supervisor_id?: number | null;
  base_salary?: number;
  bank_account?: string | null;
  tax_number?: string | null;
  pension_rate?: number;
}

export interface Settings {
  firm_name: string;
  deployment_mode: "local" | "lan" | "cloud";
  server_url?: string | null;
}

export interface PayrollItem {
  id: number;
  payroll_run_id: number;
  employee_id: number;
  evaluation_id: number | null;
  base_salary: number;
  performance_score: number | null;
  bonus_percentage: number | null;
  bonus_amount: number | null;
  allowances: number;
  gross_pay: number;
  paye_tax: number;
  pension: number;
  other_deductions: number;
  net_pay: number;
  status: string;
}

export interface PayrollRun {
  id: number;
  period: string;
  status: string;
  created_by: string;
  created_at: string;
  processed_at: string | null;
  items: PayrollItem[];
}

export interface Payslip {
  company_name: string;
  employee_id: number;
  employee_name: string;
  department: string;
  period: string;
  item: PayrollItem;
}

export interface PayrollSummary {
  gross_pay: number;
  paye_tax: number;
  pension: number;
  net_pay: number;
}

export interface SyncStatus {
  deployment_mode: "local" | "lan" | "cloud";
  server_url: string | null;
  last_sync_at: string | null;
  pending_count: number;
  connection: "local" | "demo";
}

export interface SyncLog {
  id: number;
  at: string;
  direction: "push" | "pull" | "both";
  records_pushed: number;
  records_pulled: number;
  conflicts: number;
  status: "ok" | "error";
  message: string | null;
}

export interface SyncSummary {
  status: "ok" | "disabled";
  pushed: number;
  pulled: number;
  conflicts: number;
}

export interface AssistantReply {
  intent: string;
  answer: string;
  suggestions: string[];
  data_points?: Record<string, unknown>;
}

export interface AssistantSuggestions {
  prompts: string[];
  proactive: string[];
}

export interface EvaluationInput {
  employee_id: string;
  evaluation_date: string;
  dimensions: { dimension_name: string; score: number; comment?: string | undefined }[];
  overall_comment?: string | undefined;
}
