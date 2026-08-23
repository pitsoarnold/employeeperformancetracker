import { createFileRoute } from "@tanstack/react-router";
import { EvaluationFormPage } from "@/pages/EvaluationForm";

export const Route = createFileRoute("/_shell/employees/$id/evaluate")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "New Evaluation — WPS Performance Tracker" },
      {
        name: "description",
        content: "Score an employee across nine performance dimensions with live averages.",
      },
      { property: "og:title", content: "New Evaluation — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Score an employee across nine performance dimensions with live averages.",
      },
    ],
  }),
  component: EvaluateRoute,
});

function EvaluateRoute() {
  const { id } = Route.useParams();
  return <EvaluationFormPage id={id} />;
}
