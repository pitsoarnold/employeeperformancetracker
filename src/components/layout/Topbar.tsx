import { Menu } from "lucide-react";
import { APP_NAME } from "@/config";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";

export function Topbar({ title, onMenu }: { title: string; onMenu: () => void }) {
  const { user } = useAuth();
  const initials = (user?.name ?? user?.email ?? "?")
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <header className="bg-card border-border sticky top-0 z-20 flex h-14 items-center gap-3 border-b px-4 md:px-6">
      <Button variant="ghost" size="icon" className="md:hidden" onClick={onMenu}>
        <Menu className="size-4" />
        <span className="sr-only">Open navigation</span>
      </Button>
      <h1 className="text-foreground truncate text-base font-semibold">{title}</h1>
      <div className="ml-auto flex items-center gap-4">
        <span className="text-muted-foreground hidden text-sm font-medium lg:inline">
          {APP_NAME}
        </span>
        <div className="flex items-center gap-2">
          <div className="bg-primary/10 text-primary flex size-8 items-center justify-center rounded-full text-xs font-semibold">
            {initials}
          </div>
          <div className="hidden leading-tight sm:block">
            <p className="text-foreground text-sm font-medium">{user?.name ?? "Signed in"}</p>
            <p className="text-muted-foreground text-xs">{user?.email}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
