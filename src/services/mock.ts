import { DIMENSIONS } from "@/constants/dimensions";
import type {
  DashboardSummary,
  Employee,
  EmployeeInput,
  Evaluation,
  EvaluationInput,
  LoginResponse,
  PerformanceOverview,
  Report,
  ReportInput,
  Workplan,
  WorkplanInput,
} from "@/types";

/**
 * Mock data layer used only when VITE_USE_MOCK=true.
 * Lets the UI be previewed without the REST backend running.
 */

const delay = <T>(value: T) => new Promise<T>((resolve) => setTimeout(() => resolve(value), 350));

const employees: Employee[] = [
  {
    id: "e1",
    name: "Thabo Mokoena",
    email: "thabo@wps.local",
    department: "Operations",
    job_title: "Operations Lead",
    created_at: "2026-01-12T09:00:00Z",
    updated_at: "2026-01-12T09:00:00Z",
  },
  {
    id: "e2",
    name: "Lerato Dlamini",
    email: "lerato@wps.local",
    department: "Sales",
    job_title: "Account Executive",
    created_at: "2026-02-03T09:00:00Z",
    updated_at: "2026-02-03T09:00:00Z",
  },
  {
    id: "e3",
    name: "Nadia Petersen",
    email: "nadia@wps.local",
    department: "IT",
    job_title: "Systems Engineer",
    created_at: "2026-03-21T09:00:00Z",
    updated_at: "2026-03-21T09:00:00Z",
  },
];

const evaluations: Evaluation[] = [];
const workplans: Workplan[] = [];

function mockEmployeeId(employeeId: number) {
  return employees.find((employee) => Number(employee.id.replace(/\D/g, "")) === employeeId)?.id;
}

function buildEvaluation(input: EvaluationInput): Evaluation {
  const id = `ev${evaluations.length + 1}`;
  const dims = input.dimensions.map((d, i) => ({
    id: `${id}-d${i}`,
    evaluation_id: id,
    dimension_name: d.dimension_name,
    score: d.score,
    comment: d.comment,
    weight: DIMENSIONS.find((x) => x.name === d.dimension_name)?.weight ?? 1,
  }));
  const weights = dims.reduce((sum, d) => sum + d.weight, 0) || 1;
  const overall = dims.reduce((sum, d) => sum + d.score * d.weight, 0) / weights;
  return {
    id,
    employee_id: input.employee_id,
    employee_name: employees.find((e) => e.id === input.employee_id)?.name,
    evaluation_date: input.evaluation_date,
    overall_score: Number(overall.toFixed(2)),
    overall_percentage: Number((overall * 20).toFixed(1)),
    overall_comment: input.overall_comment,
    dimensions: dims,
    created_by: "Demo Admin",
    created_at: new Date().toISOString(),
    status: "Completed",
  };
}

export const login = (email: string): Promise<LoginResponse> =>
  delay({
    token: "mock-token",
    user: { id: "u1", name: "Demo Admin", email, role: "admin" },
  });

export const listEmployees = () =>
  delay(
    employees.map((e) => ({
      ...e,
      latest_score:
        evaluations.filter((ev) => ev.employee_id === e.id).at(-1)?.overall_score ?? null,
    })),
  );

export const getEmployee = (id: string) => {
  const found = employees.find((e) => e.id === id);
  if (!found) return Promise.reject(new Error("Employee not found"));
  return delay(found);
};

export const createEmployee = (input: EmployeeInput) => {
  const employee: Employee = {
    id: `e${employees.length + 1}`,
    ...input,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
  employees.push(employee);
  return delay(employee);
};

export const updateEmployee = (id: string, input: EmployeeInput) => {
  const index = employees.findIndex((e) => e.id === id);
  if (index === -1) return Promise.reject(new Error("Employee not found"));
  employees[index] = { ...employees[index]!, ...input, updated_at: new Date().toISOString() };
  return delay(employees[index]!);
};

export const deleteEmployee = (id: string) => {
  const index = employees.findIndex((e) => e.id === id);
  if (index >= 0) employees.splice(index, 1);
  return delay(undefined as void);
};

export const listEmployeeEvaluations = (id: string) =>
  delay(evaluations.filter((e) => e.employee_id === id));

export const getEvaluation = (id: string) => {
  const found = evaluations.find((e) => e.id === id);
  if (!found) return Promise.reject(new Error("Evaluation not found"));
  return delay(found);
};

export const createEvaluation = (input: EvaluationInput) => {
  const evaluation = buildEvaluation(input);
  evaluations.push(evaluation);
  return delay(evaluation);
};

export const getDashboardSummary = (): Promise<DashboardSummary> => {
  const departments = [...new Set(employees.map((e) => e.department))];
  const scores = evaluations.map((e) => e.overall_score);
  return delay({
    total_employees: employees.length,
    average_score: scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : 0,
    evaluation_count: evaluations.length,
    department_breakdown: departments.map((department) => {
      const ids = employees.filter((e) => e.department === department).map((e) => e.id);
      const deptScores = evaluations
        .filter((e) => ids.includes(e.employee_id))
        .map((e) => e.overall_score);
      return {
        department,
        average_score: deptScores.length
          ? deptScores.reduce((a, b) => a + b, 0) / deptScores.length
          : 0,
        employee_count: ids.length,
      };
    }),
  });
};

export const listWorkplans = (employeeId?: number) =>
  delay(workplans.filter((plan) => employeeId === undefined || plan.employee_id === employeeId));

export const createWorkplan = (input: WorkplanInput) => {
  const employeeId = mockEmployeeId(input.employee_id);
  const employee = employees.find((item) => item.id === employeeId);
  if (!employee) return Promise.reject(new Error("Employee not found"));
  const workplan: Workplan = {
    id: workplans.length + 1,
    employee_id: input.employee_id,
    employee_name: employee.name,
    title: input.title,
    period: input.period,
    tasks: input.tasks,
    created_at: new Date().toISOString(),
    report: null,
  };
  workplans.unshift(workplan);
  return delay(workplan);
};

export const submitReport = (input: ReportInput): Promise<Report> => {
  const workplan = workplans.find((item) => item.id === input.workplan_id);
  if (!workplan) return Promise.reject(new Error("Workplan not found"));
  if (workplan.report) return Promise.reject(new Error("A report has already been submitted"));
  const report: Report = {
    id: input.workplan_id,
    workplan_id: input.workplan_id,
    summary: input.summary,
    completed_tasks: input.completed_tasks,
    self_reported_percentage: Number(
      ((input.completed_tasks.length / workplan.tasks.length) * 100).toFixed(1),
    ),
    submitted_at: new Date().toISOString(),
  };
  workplan.report = report;
  return delay(report);
};

export const getPerformanceOverview = (): Promise<PerformanceOverview[]> =>
  delay(
    employees.map((employee) => {
      const employeeId = Number(employee.id.replace(/\D/g, ""));
      const workplan = workplans.find((item) => item.employee_id === employeeId);
      const evaluation = evaluations.filter((item) => item.employee_id === employee.id).at(-1);
      const selfReported = workplan?.report?.self_reported_percentage ?? null;
      const supervisorScore = evaluation ? evaluation.overall_percentage : null;
      return {
        employee_id: employeeId,
        employee_name: employee.name,
        department: employee.department,
        workplan_id: workplan?.id ?? null,
        workplan_title: workplan?.title ?? null,
        self_reported_percentage: selfReported,
        supervisor_score: supervisorScore,
        performance_index:
          selfReported !== null && supervisorScore !== null
            ? Number(((selfReported + supervisorScore) / 2).toFixed(1))
            : null,
      };
    }),
  );
