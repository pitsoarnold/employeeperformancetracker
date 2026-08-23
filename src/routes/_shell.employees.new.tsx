import { createFileRoute } from "@tanstack/react-router";
import { EmployeeFormPage } from "@/pages/EmployeeForm";

export const Route = createFileRoute("/_shell/employees/new")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Add Employee — WPS Performance Tracker" },
      { name: "description", content: "Create a new employee record for performance tracking." },
      { property: "og:title", content: "Add Employee — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Create a new employee record for performance tracking.",
      },
    ],
  }),
  component: () => <EmployeeFormPage />,
});
