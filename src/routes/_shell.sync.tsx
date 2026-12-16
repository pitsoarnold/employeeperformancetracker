import { createFileRoute } from "@tanstack/react-router";
import { SyncPage } from "@/pages/Sync";

export const Route = createFileRoute("/_shell/sync")({
  component: SyncPage,
});
