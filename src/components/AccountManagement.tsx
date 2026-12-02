import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, KeyRound, UserPlus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api } from "@/services/api";
import type { Account } from "@/types";

const accountsKey = ["accounts"] as const;

export function AccountManagement() {
  const queryClient = useQueryClient();
  const accounts = useQuery({ queryKey: accountsKey, queryFn: api.listAccounts });
  const [resettingId, setResettingId] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const refreshAccounts = () => queryClient.invalidateQueries({ queryKey: accountsKey });
  const createAccount = useMutation({
    mutationFn: api.createAccount,
    onSuccess: refreshAccounts,
  });
  const approveAccount = useMutation({
    mutationFn: api.approveAccount,
    onSuccess: refreshAccounts,
  });
  const resetPassword = useMutation({
    mutationFn: ({ id, password }: { id: string; password: string }) =>
      api.resetAccountPassword(id, password),
    onSuccess: () => {
      setResettingId(null);
      refreshAccounts();
    },
  });

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    try {
      await createAccount.mutateAsync({
        name: String(form.get("name") ?? "").trim(),
        email: String(form.get("email") ?? "").trim(),
        password: String(form.get("password") ?? ""),
        role: String(form.get("role") ?? "employee"),
        department: String(form.get("department") ?? "").trim(),
        job_title: String(form.get("job_title") ?? "").trim(),
      });
      formElement.reset();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Account creation failed");
    }
  }

  async function handleReset(event: React.FormEvent<HTMLFormElement>, account: Account) {
    event.preventDefault();
    setFormError(null);
    const password = String(new FormData(event.currentTarget).get("password") ?? "");
    try {
      await resetPassword.mutateAsync({ id: account.id, password });
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Password reset failed");
    }
  }

  const mutationError = [createAccount.error, approveAccount.error, resetPassword.error].find(
    Boolean,
  );

  return (
    <Card className="space-y-5 p-6">
      <div>
        <h2 className="text-foreground font-semibold">Account administration</h2>
        <p className="text-muted-foreground mt-1 text-sm">
          Approve employee registrations, manage roles, and reset passwords locally.
        </p>
      </div>

      <form onSubmit={handleCreate} className="grid gap-3 rounded-lg border p-4 sm:grid-cols-2">
        <h3 className="font-medium sm:col-span-2">Create an account</h3>
        <div className="space-y-1.5">
          <Label htmlFor="account-name">Full name</Label>
          <Input id="account-name" name="name" autoComplete="name" minLength={2} required />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="account-email">Work email</Label>
          <Input id="account-email" name="email" type="email" autoComplete="email" required />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="account-password">Temporary password (8+ characters)</Label>
          <Input
            id="account-password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
            required
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="account-role">Role</Label>
          <select
            id="account-role"
            name="role"
            className="border-input bg-background focus-visible:ring-ring h-9 w-full rounded-md border px-3 text-sm"
            defaultValue="employee"
          >
            <option value="employee">Employee</option>
            <option value="supervisor">Supervisor / HR</option>
            <option value="admin">Administrator</option>
          </select>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="account-department">Department (employee)</Label>
          <Input id="account-department" name="department" />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="account-job-title">Job title (employee)</Label>
          <Input id="account-job-title" name="job_title" />
        </div>
        <Button type="submit" className="sm:col-span-2" disabled={createAccount.isPending}>
          <UserPlus className="size-4" />
          Create account
        </Button>
      </form>

      {formError || mutationError ? (
        <p className="text-destructive text-sm" role="alert">
          {formError ?? mutationError?.message}
        </p>
      ) : null}
      {accounts.isError ? (
        <p className="text-destructive text-sm" role="alert">
          {accounts.error.message}
        </p>
      ) : null}

      <ul className="divide-border divide-y">
        {(accounts.data ?? []).map((account) => (
          <li key={account.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
            <div className="min-w-52">
              <p className="font-medium">{account.name}</p>
              <p className="text-muted-foreground text-sm">
                {account.email} · {account.role}
              </p>
              <p className="text-muted-foreground text-xs">
                {account.is_approved ? "Approved" : "Awaiting approval"}
                {account.password_reset_requested ? " · Password reset requested" : ""}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {!account.is_approved ? (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={approveAccount.isPending}
                  onClick={() => approveAccount.mutate(account.id)}
                >
                  <Check className="size-4" />
                  Approve
                </Button>
              ) : null}
              {resettingId === account.id ? (
                <form onSubmit={(event) => void handleReset(event, account)} className="flex gap-2">
                  <Input
                    name="password"
                    type="password"
                    autoComplete="new-password"
                    placeholder="New password"
                    aria-label={`New password for ${account.name}`}
                    minLength={8}
                    maxLength={72}
                    required
                  />
                  <Button type="submit" size="sm" disabled={resetPassword.isPending}>
                    Save
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setResettingId(null)}
                  >
                    Cancel
                  </Button>
                </form>
              ) : (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setResettingId(account.id)}
                >
                  <KeyRound className="size-4" />
                  Reset password
                </Button>
              )}
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
