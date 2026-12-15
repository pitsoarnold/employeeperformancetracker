import { Link } from "@tanstack/react-router";
import { ClipboardCheck, LayoutDashboard, ListChecks, LogOut, Users, X } from "lucide-react";
import { Separator } from "@/components/ui/separator";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const links = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/employees", label: "Employees", icon: Users },
  { to: "/evaluations/workflow", label: "Evaluation Workflow", icon: ListChecks },
  { to: "/workplans", label: "Workplans & Reports", icon: ClipboardCheck },
] as const;

interface SidebarProps {
  open: boolean;
  onClose: () => void;
  onLogout: () => void;
}

export function Sidebar({ open, onClose, onLogout }: SidebarProps) {
  return (
    <>
      {open ? (
        <div
          className="fixed inset-0 z-30 bg-black/40 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      ) : null}
      <aside
        className={cn(
          "bg-sidebar border-sidebar-border fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r transition-transform duration-200 md:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex h-14 items-center justify-between px-4">
          <Link to="/dashboard" className="flex items-center gap-3" onClick={onClose}>
            <img
              src="/WPS%20LOGO.png"
              alt="Workplace Solutions"
              className="h-9 w-auto max-w-36 object-contain"
            />
            <span className="text-sidebar-foreground text-sm font-semibold">
              Performance Tracker
            </span>
          </Link>
          <Button variant="ghost" size="icon" className="md:hidden" onClick={onClose}>
            <X className="size-4" />
            <span className="sr-only">Close navigation</span>
          </Button>
        </div>
        <Separator />
        <nav aria-label="Primary navigation" className="flex-1 space-y-1 p-3">
          {links.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              onClick={onClose}
              className="text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors"
              activeProps={{ className: "bg-primary/10 text-primary hover:bg-primary/10" }}
            >
              <Icon className="size-4" />
              {label}
            </Link>
          ))}
        </nav>
        <Separator />
        <div className="p-3">
          <button
            type="button"
            onClick={onLogout}
            className="text-sidebar-foreground/80 hover:bg-destructive/10 hover:text-destructive flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors"
          >
            <LogOut className="size-4" />
            Logout
          </button>
        </div>
      </aside>
    </>
  );
}
