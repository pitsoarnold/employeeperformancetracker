import { useState } from "react";
import { Outlet, createFileRoute, useNavigate, useRouterState } from "@tanstack/react-router";
import { Loader2 } from "lucide-react";
import { Sidebar } from "@/components/layout/Sidebar";
import { Topbar } from "@/components/layout/Topbar";
import { WpsAssistant } from "@/components/WpsAssistant";
import { useAuth } from "@/context/AuthContext";

export const Route = createFileRoute("/_shell")({
  ssr: false,
  component: ShellLayout,
});

function titleForPath(pathname: string): string {
  if (pathname.startsWith("/dashboard")) return "Dashboard";
  if (pathname.startsWith("/workplans")) return "Workplans & Reports";
  if (pathname === "/employees") return "Employees";
  if (pathname === "/employees/new") return "Add Employee";
  if (pathname.endsWith("/edit")) return "Edit Employee";
  if (pathname.endsWith("/evaluate")) return "New Evaluation";
  if (pathname.startsWith("/evaluations")) return "Evaluation Detail";
  if (pathname.startsWith("/employees/")) return "Employee Detail";
  return "WPS Performance Tracker";
}

function ShellLayout() {
  const navigate = useNavigate();
  const { isAuthenticated, isReady, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const pathname = useRouterState({ select: (state) => state.location.pathname });

  if (!isReady) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="text-muted-foreground size-6 animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    void navigate({ to: "/login", replace: true });
    return null;
  }

  return (
    <div className="bg-background min-h-screen">
      <Sidebar
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        onLogout={() => {
          logout();
          void navigate({ to: "/login", replace: true });
        }}
      />
      <div className="md:pl-60">
        <Topbar title={titleForPath(pathname)} onMenu={() => setMenuOpen(true)} />
        <main className="p-4 md:p-6">
          <Outlet />
        </main>
        <WpsAssistant />
      </div>
    </div>
  );
}
