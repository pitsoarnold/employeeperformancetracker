import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Loader2, ReceiptText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useAuth } from "@/context/AuthContext";
import { api, queryKeys } from "@/services/api";
import type { Payslip } from "@/types";

function currentPeriod() {
  return new Date().toISOString().slice(0, 7);
}

export function PayrollPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [period, setPeriod] = useState(currentPeriod());
  const [selectedRunId, setSelectedRunId] = useState<number | null>(null);
  const [selectedPayslip, setSelectedPayslip] = useState<Payslip | null>(null);
  const runs = useQuery({
    queryKey: queryKeys.payrollRuns,
    queryFn: api.listPayrollRuns,
    enabled: user?.role === "admin" || user?.role === "hr",
  });
  const employees = useQuery({
    queryKey: queryKeys.employees,
    queryFn: api.listEmployees,
    enabled: user?.role === "admin" || user?.role === "hr",
  });
  const selectedRun = useQuery({
    queryKey: queryKeys.payrollRun(selectedRunId ?? 0),
    queryFn: () => api.getPayrollRun(selectedRunId!),
    enabled: selectedRunId !== null,
  });

  const generate = useMutation({
    mutationFn: () => api.generatePayrollRun(period),
    onSuccess: async (run) => {
      setSelectedRunId(run.id);
      await queryClient.invalidateQueries({ queryKey: queryKeys.payrollRuns });
    },
  });
  const process = useMutation({
    mutationFn: () => api.processPayrollRun(selectedRunId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.payrollRuns });
      if (selectedRunId)
        queryClient.invalidateQueries({ queryKey: queryKeys.payrollRun(selectedRunId) });
    },
  });
  const markPaid = useMutation({
    mutationFn: () => api.markPayrollRunPaid(selectedRunId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.payrollRuns });
      if (selectedRunId)
        queryClient.invalidateQueries({ queryKey: queryKeys.payrollRun(selectedRunId) });
    },
  });

  const employeeNames = useMemo(
    () => new Map((employees.data ?? []).map((employee) => [String(employee.id), employee.name])),
    [employees.data],
  );

  if (user?.role !== "admin" && user?.role !== "hr") {
    return <Card className="p-6 text-sm text-destructive">Not authorised</Card>;
  }

  const run = selectedRun.data;
  return (
    <div className="space-y-6">
      <Card className="p-6">
        <h2 className="text-lg font-semibold">Payroll runs</h2>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <label className="text-sm font-medium" htmlFor="payroll-period">
              Period
            </label>
            <Input
              id="payroll-period"
              type="month"
              value={period}
              onChange={(event) => setPeriod(event.target.value)}
            />
          </div>
          <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
            {generate.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <ReceiptText className="size-4" />
            )}
            Generate payroll run
          </Button>
        </div>
      </Card>

      {(runs.data ?? []).length === 0 ? (
        <Card className="p-6 text-sm text-muted-foreground">
          No payroll runs yet — generate one for this month.
        </Card>
      ) : (
        <Card className="p-6">
          <h3 className="font-semibold">Runs</h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {(runs.data ?? []).map((item) => (
              <Button
                key={item.id}
                variant={selectedRunId === item.id ? "default" : "outline"}
                onClick={() => setSelectedRunId(item.id)}
              >
                {item.period} · {item.status}
              </Button>
            ))}
          </div>
        </Card>
      )}

      {run ? (
        <Card className="p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-semibold">{run.period} payroll</h3>
              <p className="text-muted-foreground text-sm">{run.status}</p>
            </div>
            <div className="flex gap-2">
              {run.status === "Draft" ? (
                <Button onClick={() => process.mutate()}>Process run</Button>
              ) : null}
              {run.status === "Processed" ? (
                <Button onClick={() => markPaid.mutate()}>Mark paid</Button>
              ) : null}
              <Button variant="outline" onClick={() => api.downloadPayrollCsv(run.id)}>
                <Download className="size-4" /> Export CSV
              </Button>
            </div>
          </div>
          <div className="mt-4 overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Employee</TableHead>
                  <TableHead>Base</TableHead>
                  <TableHead>Score</TableHead>
                  <TableHead>Bonus %</TableHead>
                  <TableHead>Bonus LSL</TableHead>
                  <TableHead>Gross</TableHead>
                  <TableHead>PAYE</TableHead>
                  <TableHead>Pension</TableHead>
                  <TableHead>Net</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {run.items.map((item) => (
                  <TableRow
                    key={item.id}
                    className="cursor-pointer"
                    onClick={async () => setSelectedPayslip(await api.getPayslip(item.id))}
                  >
                    <TableCell>
                      {employeeNames.get(String(item.employee_id)) ?? item.employee_id}
                    </TableCell>
                    <TableCell>{item.base_salary.toLocaleString()}</TableCell>
                    <TableCell>{item.performance_score?.toFixed(1) ?? "—"}%</TableCell>
                    <TableCell>{item.bonus_percentage?.toFixed(1) ?? "0"}%</TableCell>
                    <TableCell>{item.bonus_amount?.toLocaleString()}</TableCell>
                    <TableCell>{item.gross_pay.toLocaleString()}</TableCell>
                    <TableCell>{item.paye_tax.toLocaleString()}</TableCell>
                    <TableCell>{item.pension.toLocaleString()}</TableCell>
                    <TableCell>{item.net_pay.toLocaleString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Card>
      ) : null}

      <Dialog
        open={Boolean(selectedPayslip)}
        onOpenChange={(open) => !open && setSelectedPayslip(null)}
      >
        <DialogContent className="max-w-xl">
          {selectedPayslip ? (
            <>
              <DialogHeader>
                <DialogTitle>{selectedPayslip.company_name} payslip</DialogTitle>
              </DialogHeader>
              <div className="space-y-2 text-sm">
                <p>
                  <strong>Employee:</strong> {selectedPayslip.employee_name}
                </p>
                <p>
                  <strong>Period:</strong> {selectedPayslip.period}
                </p>
                <p>
                  <strong>Base salary:</strong> LSL{" "}
                  {selectedPayslip.item.base_salary.toLocaleString()}
                </p>
                <p>
                  <strong>Bonus:</strong> LSL{" "}
                  {selectedPayslip.item.bonus_amount?.toLocaleString() ?? "0"}
                </p>
                <p>
                  <strong>Gross pay:</strong> LSL {selectedPayslip.item.gross_pay.toLocaleString()}
                </p>
                <p>
                  <strong>PAYE:</strong> LSL {selectedPayslip.item.paye_tax.toLocaleString()}
                </p>
                <p>
                  <strong>Pension:</strong> LSL {selectedPayslip.item.pension.toLocaleString()}
                </p>
                <p>
                  <strong>Net pay:</strong> LSL {selectedPayslip.item.net_pay.toLocaleString()}
                </p>
              </div>
            </>
          ) : null}
        </DialogContent>
      </Dialog>
    </div>
  );
}
