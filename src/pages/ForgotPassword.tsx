import { useState } from "react";
import { Link } from "@tanstack/react-router";
import { AlertCircle, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api } from "@/services/api";

export function ForgotPasswordPage() {
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    const email = String(new FormData(event.currentTarget).get("email") ?? "").trim();
    try {
      const result = await api.requestPasswordReset(email);
      setMessage(result.message);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to submit the request");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="from-primary/10 via-background to-background flex min-h-screen items-center justify-center bg-gradient-to-b px-4">
      <Card className="w-full max-w-md p-8">
        <img
          src="/WPS%20LOGO.png"
          alt="Workplace Solutions"
          className="mx-auto mb-5 h-14 w-auto max-w-48 object-contain"
        />
        <h1 className="text-foreground text-center text-xl font-semibold">Reset your password</h1>
        <p className="text-muted-foreground mt-2 text-center text-sm">
          Submit a request for your WPS administrator to securely reset your account.
        </p>
        {message ? (
          <p
            className="bg-success/10 mt-6 rounded-md border border-success/30 p-4 text-sm"
            role="status"
          >
            {message}
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="email">Account email</Label>
              <Input id="email" name="email" type="email" autoComplete="email" required />
            </div>
            {error ? (
              <div
                className="border-destructive/30 bg-destructive/10 text-destructive flex items-start gap-2 rounded-md border p-3 text-sm"
                role="alert"
              >
                <AlertCircle className="mt-0.5 size-4 shrink-0" />
                {error}
              </div>
            ) : null}
            <Button type="submit" className="w-full" disabled={submitting}>
              {submitting ? <Loader2 className="size-4 animate-spin" /> : null}
              Submit reset request
            </Button>
          </form>
        )}
        <p className="mt-5 text-center text-sm">
          <Link to="/login" className="text-primary underline-offset-4 hover:underline">
            Return to sign in
          </Link>
        </p>
      </Card>
    </main>
  );
}
