import { createFileRoute } from "@tanstack/react-router";
import { WorkplansPage } from "@/pages/Workplans";

export const Route = createFileRoute("/_shell/workplans")({
  ssr: false,
  component: WorkplansPage,
});
