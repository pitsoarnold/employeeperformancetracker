import { useEffect } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/context/AuthContext";

export const Route = createFileRoute("/")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "WPS Employee Performance Tracker" },
      {
        name: "description",
        content:
          "Evaluate employees across nine performance dimensions, track scores and export reports.",
      },
      { property: "og:title", content: "WPS Employee Performance Tracker" },
      {
        property: "og:description",
        content:
          "Evaluate employees across nine performance dimensions, track scores and export reports.",
      },
    ],
  }),
  component: Index,
});

function Index() {
  const navigate = useNavigate();
  const { isAuthenticated, isReady } = useAuth();

  useEffect(() => {
    if (!isReady) return;
    void navigate({ to: isAuthenticated ? "/dashboard" : "/login", replace: true });
  }, [isReady, isAuthenticated, navigate]);

  return (
    <div className="bg-background flex min-h-screen items-center justify-center">
      <Loader2 className="text-muted-foreground size-6 animate-spin" />
      <span className="sr-only">Loading WPS Employee Performance Tracker</span>
    </div>
  );
}
