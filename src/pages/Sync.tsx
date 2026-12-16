import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Cloud, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useAuth } from "@/context/AuthContext";
import { api, queryKeys } from "@/services/api";

export function SyncPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [result, setResult] = useState<string | null>(null);
  const status = useQuery({
    queryKey: queryKeys.syncStatus,
    queryFn: api.getSyncStatus,
    enabled: user?.role === "admin",
  });
  const logs = useQuery({
    queryKey: queryKeys.syncLogs,
    queryFn: api.listSyncLogs,
    enabled: user?.role === "admin",
  });
  const sync = useMutation({
    mutationFn: api.runSyncNow,
    onSuccess: async (summary) => {
      setResult(
        `Pushed ${summary.pushed} records, Pulled ${summary.pulled} records, Conflicts: ${summary.conflicts}`,
      );
      await queryClient.invalidateQueries({ queryKey: queryKeys.syncStatus });
      await queryClient.invalidateQueries({ queryKey: queryKeys.syncLogs });
    },
  });

  if (user?.role !== "admin") {
    return <Card className="p-6 text-sm text-destructive">Not authorised</Card>;
  }

  const demo = import.meta.env["VITE_WPS_SYNC_DEMO"] === "1";
  return (
    <div className="space-y-6">
      <Card className="p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <Cloud className="size-5" /> Cloud sync
            </h2>
            <p className="text-muted-foreground mt-1 text-sm">
              Mode: {status.data?.deployment_mode ?? "local"} · Server:{" "}
              {status.data?.server_url ?? "Not configured"}
            </p>
            <p className="text-muted-foreground text-sm">
              Pending records: {status.data?.pending_count ?? 0} · Last sync:{" "}
              {status.data?.last_sync_at
                ? new Date(status.data.last_sync_at).toLocaleString()
                : "Never"}
            </p>
            {demo ? (
              <span className="mt-2 inline-flex rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-xs font-semibold text-amber-700">
                Demo sync simulator active
              </span>
            ) : null}
          </div>
          <Button
            onClick={() => sync.mutate()}
            disabled={sync.isPending || status.data?.deployment_mode === "local"}
          >
            {sync.isPending ? <Loader2 className="size-4 animate-spin" /> : null}
            Sync Now
          </Button>
        </div>
        {status.data?.deployment_mode === "local" ? (
          <p className="mt-4 text-sm text-muted-foreground">
            Cloud sync is disabled — set deployment mode to cloud and server URL in Settings.
          </p>
        ) : null}
        {result ? (
          <p className="mt-4 rounded border p-3 text-sm" role="status">
            {result}
          </p>
        ) : null}
      </Card>

      <Card className="p-6">
        <h3 className="font-semibold">Sync log</h3>
        <div className="mt-3 overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Time</TableHead>
                <TableHead>Direction</TableHead>
                <TableHead>Pushed</TableHead>
                <TableHead>Pulled</TableHead>
                <TableHead>Conflicts</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(logs.data ?? []).map((log) => (
                <TableRow key={log.id}>
                  <TableCell>{new Date(log.at).toLocaleString()}</TableCell>
                  <TableCell>{log.direction}</TableCell>
                  <TableCell>{log.records_pushed}</TableCell>
                  <TableCell>{log.records_pulled}</TableCell>
                  <TableCell>{log.conflicts}</TableCell>
                  <TableCell>{log.status}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Card>
    </div>
  );
}
