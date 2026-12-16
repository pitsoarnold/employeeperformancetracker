import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { DEPARTMENTS } from "@/config";
import { api, queryKeys } from "@/services/api";
import type { EmployeeInput } from "@/types";

type Errors = Partial<Record<keyof EmployeeInput, string>>;

export function EmployeeFormPage({ id }: { id?: string }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const isEdit = Boolean(id);

  const existing = useQuery({
    queryKey: queryKeys.employee(id ?? ""),
    queryFn: () => api.getEmployee(id!),
    enabled: isEdit,
  });

  const [form, setForm] = useState<EmployeeInput>({
    name: "",
    email: "",
    department: "",
    job_title: "",
    branch: "",
    base_salary: 0,
    bank_account: "",
    tax_number: "",
    pension_rate: 0,
  });
  const [errors, setErrors] = useState<Errors>({});
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    if (existing.data) {
      setForm({
        name: existing.data.name,
        email: existing.data.email,
        department: existing.data.department,
        job_title: existing.data.job_title,
        branch: existing.data.branch ?? "",
        base_salary: existing.data.base_salary ?? 0,
        bank_account: existing.data.bank_account ?? "",
        tax_number: existing.data.tax_number ?? "",
        pension_rate: existing.data.pension_rate ?? 0,
      });
    }
  }, [existing.data]);

  const save = useMutation({
    mutationFn: (input: EmployeeInput) =>
      isEdit ? api.updateEmployee(id!, input) : api.createEmployee(input),
    onSuccess: async (employee) => {
      toast.success(isEdit ? "Employee updated" : "Employee created");
      await queryClient.invalidateQueries({ queryKey: queryKeys.employees });
      if (isEdit) await queryClient.invalidateQueries({ queryKey: queryKeys.employee(id!) });
      await navigate({ to: "/employees/$id", params: { id: employee.id } });
    },
    onError: (error) => setApiError(error instanceof Error ? error.message : "Save failed"),
  });

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setApiError(null);
    const next: Errors = {};
    if (form.name.trim().length < 2) next.name = "Full name must be at least 2 characters";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim()))
      next.email = "Enter a valid email address";
    if (!form.department) next.department = "Department is required";
    if (form.job_title.trim().length < 2)
      next.job_title = "Job title must be at least 2 characters";
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    save.mutate({
      name: form.name.trim(),
      email: form.email.trim(),
      department: form.department,
      job_title: form.job_title.trim(),
      branch: form.branch?.trim() || null,
      base_salary: form.base_salary ?? 0,
      bank_account: form.bank_account?.trim() || null,
      tax_number: form.tax_number?.trim() || null,
      pension_rate: form.pension_rate ?? 0,
    });
  }

  return (
    <div className="space-y-6">
      <Link
        to="/employees"
        className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 text-sm"
      >
        <ArrowLeft className="size-4" />
        Back to Employees
      </Link>

      <Card className="max-w-2xl p-6">
        <h2 className="text-foreground text-lg font-semibold">
          {isEdit ? "Edit employee" : "Add employee"}
        </h2>

        {isEdit && existing.isLoading ? (
          <Skeleton className="h-64 w-full" />
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            <div className="space-y-1.5">
              <Label htmlFor="name">
                Full Name <span className="text-destructive">*</span>
              </Label>
              <Input
                id="name"
                value={form.name}
                onChange={(event) => setForm({ ...form, name: event.target.value })}
                aria-invalid={Boolean(errors.name)}
              />
              {errors.name ? <p className="text-destructive text-sm">{errors.name}</p> : null}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="email">
                Email <span className="text-destructive">*</span>
              </Label>
              <Input
                id="email"
                type="email"
                value={form.email}
                onChange={(event) => setForm({ ...form, email: event.target.value })}
                aria-invalid={Boolean(errors.email)}
              />
              {errors.email ? <p className="text-destructive text-sm">{errors.email}</p> : null}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="department">
                Department <span className="text-destructive">*</span>
              </Label>
              <Select
                value={form.department}
                onValueChange={(value) => setForm({ ...form, department: value })}
              >
                <SelectTrigger id="department">
                  <SelectValue placeholder="Select a department" />
                </SelectTrigger>
                <SelectContent>
                  {DEPARTMENTS.map((dept) => (
                    <SelectItem key={dept} value={dept}>
                      {dept}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.department ? (
                <p className="text-destructive text-sm">{errors.department}</p>
              ) : null}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="job_title">
                Job Title <span className="text-destructive">*</span>
              </Label>
              <Input
                id="job_title"
                value={form.job_title}
                onChange={(event) => setForm({ ...form, job_title: event.target.value })}
                aria-invalid={Boolean(errors.job_title)}
              />
              {errors.job_title ? (
                <p className="text-destructive text-sm">{errors.job_title}</p>
              ) : null}
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="branch">Branch</Label>
              <Input
                id="branch"
                value={form.branch ?? ""}
                onChange={(event) => setForm({ ...form, branch: event.target.value })}
                placeholder="Maseru"
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="base-salary">Base Salary (LSL)</Label>
              <Input
                id="base-salary"
                type="number"
                min={0}
                step={100}
                value={form.base_salary ?? 0}
                onChange={(event) => setForm({ ...form, base_salary: Number(event.target.value) })}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="bank-account">Bank Account</Label>
              <Input
                id="bank-account"
                value={form.bank_account ?? ""}
                onChange={(event) => setForm({ ...form, bank_account: event.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tax-number">Tax Number</Label>
              <Input
                id="tax-number"
                value={form.tax_number ?? ""}
                onChange={(event) => setForm({ ...form, tax_number: event.target.value })}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="pension-rate">Pension Rate (%)</Label>
              <Input
                id="pension-rate"
                type="number"
                min={0}
                max={100}
                step={0.5}
                value={(form.pension_rate ?? 0) * 100}
                onChange={(event) =>
                  setForm({ ...form, pension_rate: Number(event.target.value) / 100 })
                }
              />
            </div>

            {apiError ? (
              <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
                {apiError}
              </div>
            ) : null}

            <div className="flex gap-2">
              <Button type="submit" disabled={save.isPending}>
                {save.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
                {isEdit ? "Save changes" : "Create employee"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate({ to: "/employees" })}
              >
                Cancel
              </Button>
            </div>
          </form>
        )}
      </Card>
    </div>
  );
}
