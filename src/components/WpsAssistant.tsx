import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bot, Send, Sparkles, WifiOff } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/context/AuthContext";
import { api, queryKeys } from "@/services/api";
import type { AssistantReply } from "@/types";

interface Message {
  id: number;
  role: "assistant" | "user";
  text: string;
  suggestions?: string[];
  offline?: boolean;
}

function offlineAnswer(question: string, role: string | undefined): string {
  const normalized = question.toLowerCase();
  if (normalized.includes("bonus") || normalized.includes("incentive")) {
    return role === "employee"
      ? "Your incentive is based on your latest completed evaluation. Ask this again while connected for your exact score and LSL bonus."
      : "The incentive formula is 20% at 60%, 35% at 80%, and 50% at 100%; the dashboard provides live employee results.";
  }
  if (normalized.includes("payslip") || normalized.includes("paye") || normalized.includes("tax")) {
    return "Payroll information includes gross pay, PAYE, pension, deductions and net pay. Reconnect to view live values.";
  }
  if (normalized.includes("pending") || normalized.includes("review")) {
    return "Reconnect to the WPS backend for live pending evaluation counts.";
  }
  return "I can help with performance, bonuses, payroll, workplans, reviews, RACI, and cloud sync. Ask a specific WPS question.";
}

export function WpsAssistant() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 0,
      role: "assistant",
      text: "Hello! I’m your WPS coach. Ask me about performance, payroll, workplans or reviews.",
    },
  ]);

  const suggestions = useQuery({
    queryKey: queryKeys.assistantSuggestions,
    queryFn: api.getAssistantSuggestions,
    enabled: open && Boolean(user),
  });

  async function ask(value: string) {
    const trimmed = value.trim();
    if (!trimmed || sending) return;
    const history = messages.map((message) => ({
      role: message.role,
      content: message.text,
    }));
    setMessages((current) => [...current, { id: Date.now(), role: "user", text: trimmed }]);
    setQuestion("");
    setSending(true);
    try {
      const reply: AssistantReply = await api.askAssistant(trimmed, history);
      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          role: "assistant",
          text: reply.answer,
          suggestions: reply.suggestions,
        },
      ]);
    } catch {
      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          role: "assistant",
          text: offlineAnswer(trimmed, user?.role),
          offline: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  const roleLabel = user?.role ? user.role.charAt(0).toUpperCase() + user.role.slice(1) : "Offline";

  return (
    <div className="fixed right-4 bottom-4 z-50 flex flex-col items-end gap-3">
      {open ? (
        <section
          id="wps-assistant-panel"
          aria-labelledby="wps-assistant-title"
          className="bg-card border-border flex max-h-[min(38rem,calc(100dvh-7rem))] w-[min(26rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-xl border shadow-xl"
        >
          <header className="bg-primary text-primary-foreground flex items-center gap-3 px-4 py-3">
            <span className="bg-primary-foreground/15 flex size-9 items-center justify-center rounded-full">
              <Bot className="size-5" aria-hidden="true" />
            </span>
            <div>
              <h2 id="wps-assistant-title" className="font-semibold">
                WPS Assistant · {roleLabel}
              </h2>
              <p className="text-primary-foreground/80 text-xs">Role-aware WPS coach</p>
            </div>
          </header>

          {suggestions.data?.proactive?.length ? (
            <div className="border-border bg-muted/60 border-b px-4 py-2 text-xs">
              {suggestions.data.proactive.map((item) => (
                <p key={item}>{item}</p>
              ))}
            </div>
          ) : null}

          <div className="space-y-3 overflow-y-auto p-4" role="log" aria-live="polite">
            {messages.map((message) => (
              <div key={message.id}>
                <p
                  className={
                    message.role === "user"
                      ? "bg-primary text-primary-foreground ml-8 whitespace-pre-wrap rounded-lg px-3 py-2 text-sm"
                      : "bg-muted text-foreground mr-5 whitespace-pre-wrap rounded-lg px-3 py-2 text-sm"
                  }
                >
                  {message.offline ? <WifiOff className="mr-1 inline size-3" /> : null}
                  {message.text}
                </p>
                {message.role === "assistant" && message.suggestions?.length ? (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {message.suggestions.map((prompt) => (
                      <Button
                        key={prompt}
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => void ask(prompt)}
                      >
                        {prompt}
                      </Button>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </div>

          <div className="border-border space-y-3 border-t p-3">
            {suggestions.data?.prompts?.length ? (
              <div className="flex flex-wrap gap-2">
                {suggestions.data.prompts.map((prompt) => (
                  <Button
                    key={prompt}
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => void ask(prompt)}
                  >
                    <Sparkles className="size-3.5" />
                    {prompt}
                  </Button>
                ))}
              </div>
            ) : null}
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void ask(question);
              }}
              className="flex gap-2"
            >
              <label className="sr-only" htmlFor="assistant-question">
                Ask WPS Assistant
              </label>
              <Input
                id="assistant-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Ask a WPS question…"
                autoComplete="off"
              />
              <Button
                type="submit"
                size="icon"
                aria-label="Send message"
                disabled={!question.trim() || sending}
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
