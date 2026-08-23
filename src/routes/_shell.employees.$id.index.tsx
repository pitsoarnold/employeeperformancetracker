import { createFileRoute } from "@tanstack/react-router";
import { EmployeeDetailPage } from "@/pages/EmployeeDetail";

export const Route = createFileRoute("/_shell/employees/$id/")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Employee Detail — WPS Performance Tracker" },
      { name: "description", content: "Employee profile and full evaluation history." },
      { property: "og:title", content: "Employee Detail — WPS Performance Tracker" },
      { property: "og:description", content: "Employee profile and full evaluation history." },
    ],
  }),
  component: EmployeeDetailRoute,
});

function EmployeeDetailRoute() {
  const { id } = Route.useParams();
  return <EmployeeDetailPage id={id} />;
}
