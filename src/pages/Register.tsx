import { useState } from "react";
import { Link } from "@tanstack/react-router";
import { AlertCircle, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api } from "@/services/api";

export function RegisterPage() {
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const formData = new FormData(event.currentTarget);
    try {
      const result = await api.register({
        name: String(formData.get("name") ?? "").trim(),
        email: String(formData.get("email") ?? "").trim(),
        password: String(formData.get("password") ?? ""),
        department: String(formData.get("department") ?? "").trim(),
        job_title: String(formData.get("job_title") ?? "").trim(),
      });
      setMessage(result.message);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="from-primary/10 via-background to-background flex min-h-screen items-center justify-center bg-gradient-to-b px-4 py-8">
      <Card className="w-full max-w-lg p-8">
        <img
          src="/WPS%20LOGO.png"
          alt="Workplace Solutions"
          className="mx-auto mb-5 h-14 w-auto max-w-48 object-contain"
        />
        <h1 className="text-foreground text-center text-xl font-semibold">Employee registration</h1>
        <p className="text-muted-foreground mt-1 text-center text-sm">
          New accounts need administrator approval before sign-in.
        </p>
        {message ? (
          <div
            className="bg-success/10 text-foreground mt-6 rounded-md border border-success/30 p-4 text-sm"
            role="status"
          >
            {message}
            <p className="mt-3">
              <Link to="/login" className="text-primary underline-offset-4 hover:underline">
                Return to sign in
              </Link>
            </p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="name">Full name</Label>
              <Input
                id="name"
                name="name"
                autoComplete="name"
                required
                minLength={2}
                maxLength={120}
              />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="email">Work email</Label>
              <Input id="email" name="email" type="email" autoComplete="email" required />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="department">Department</Label>
              <Input id="department" name="department" required minLength={2} maxLength={100} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="job_title">Job title</Label>
              <Input id="job_title" name="job_title" required minLength={2} maxLength={120} />
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label htmlFor="password">Password (at least 8 characters)</Label>
              <Input
                id="password"
                name="password"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                maxLength={72}
              />
            </div>
            {error ? (
              <div
                className="border-destructive/30 bg-destructive/10 text-destructive flex items-start gap-2 rounded-md border p-3 text-sm sm:col-span-2"
                role="alert"
              >
                <AlertCircle className="mt-0.5 size-4 shrink-0" />
                {error}
              </div>
            ) : null}
            <Button type="submit" className="w-full sm:col-span-2" disabled={submitting}>
              {submitting ? <Loader2 className="size-4 animate-spin" /> : null}
              Submit registration
            </Button>
          </form>
        )}
      </Card>
    </main>
  );
}
