import { createFileRoute } from "@tanstack/react-router";
import { EvaluationWorkflowPage } from "@/pages/EvaluationWorkflow";

export const Route = createFileRoute("/_shell/evaluations/workflow")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Evaluation Workflow - WPS Performance Tracker" },
      {
        name: "description",
        content: "Pending 360-degree evaluation stages awaiting your action.",
      },
    ],
  }),
  component: EvaluationWorkflowRoute,
});

function EvaluationWorkflowRoute() {
  return <EvaluationWorkflowPage />;
}
