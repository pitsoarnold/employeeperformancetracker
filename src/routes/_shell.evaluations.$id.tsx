import { createFileRoute } from "@tanstack/react-router";
import { EvaluationDetailPage } from "@/pages/EvaluationDetail";

export const Route = createFileRoute("/_shell/evaluations/$id")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Evaluation Detail — WPS Performance Tracker" },
      {
        name: "description",
        content: "Read-only evaluation breakdown with dimension scores and PDF report download.",
      },
      { property: "og:title", content: "Evaluation Detail — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Read-only evaluation breakdown with dimension scores and PDF report download.",
      },
    ],
  }),
  component: EvaluationDetailRoute,
});

function EvaluationDetailRoute() {
  const { id } = Route.useParams();
  return <EvaluationDetailPage id={id} />;
}
