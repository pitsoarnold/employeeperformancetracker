import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";

export function SettingsPage() {
  const { user } = useAuth();
  const settings = useQuery({ queryKey: ["settings"], queryFn: api.getSettings, enabled: user?.role === "admin" });
  const [firmName, setFirmName] = useState("");
  const [mode, setMode] = useState<"local" | "lan" | "cloud">("local");
  const [serverUrl, setServerUrl] = useState("");

  useEffect(() => {
    if (!settings.data) return;
    setFirmName(settings.data.firm_name);
    setMode(settings.data.deployment_mode);
    setServerUrl(settings.data.server_url ?? "");
  }, [settings.data]);

  const update = useMutation({
    mutationFn: () =>
      api.updateSettings({
        firm_name: firmName,
        deployment_mode: mode,
        server_url: serverUrl || null,
      }),
  });

  if (user?.role !== "admin") {
    return <Card className="p-6 text-sm text-destructive">Not authorised</Card>;
  }

  return (
    <Card className="p-6">
      <h2 className="text-lg font-semibold">Deployment settings</h2>
      <p className="text-muted-foreground mb-4 text-sm">
        Cloud sync is not enabled in this version — data is stored locally on this workstation.
      </p>
      <form
        className="grid gap-4 sm:grid-cols-2"
        onSubmit={(event) => {
          event.preventDefault();
          update.mutate();
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="firm-name">Firm name</Label>
          <Input id="firm-name" value={firmName} onChange={(event) => setFirmName(event.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="deployment-mode">Deployment mode</Label>
          <select
            id="deployment-mode"
            value={mode}
            onChange={(event) => setMode(event.target.value as "local" | "lan" | "cloud")}
            className="border-input bg-background h-9 w-full rounded-md border px-3 text-sm"
          >
            <option value="local">Local workstation</option>
            <option value="lan">LAN server</option>
            <option value="cloud">Cloud-ready (not synced)</option>
          </select>
        </div>
        <div className="space-y-1.5 sm:col-span-2">
          <Label htmlFor="server-url">Server URL</Label>
          <Input id="server-url" value={serverUrl} onChange={(event) => setServerUrl(event.target.value)} />
        </div>
        <Button type="submit" disabled={update.isPending} className="sm:col-span-2">
          Save settings
        </Button>
      </form>
    </Card>
  );
}
