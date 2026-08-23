import { createFileRoute } from "@tanstack/react-router";
import { EmployeeFormPage } from "@/pages/EmployeeForm";

export const Route = createFileRoute("/_shell/employees/$id/edit")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Edit Employee — WPS Performance Tracker" },
      { name: "description", content: "Update an employee's department, role and contact detail." },
      { property: "og:title", content: "Edit Employee — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Update an employee's department, role and contact detail.",
      },
    ],
  }),
  component: EditEmployeeRoute,
});

function EditEmployeeRoute() {
  const { id } = Route.useParams();
  return <EmployeeFormPage id={id} />;
}
