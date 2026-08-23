import { createFileRoute } from "@tanstack/react-router";
import { EmployeeListPage } from "@/pages/EmployeeList";

export const Route = createFileRoute("/_shell/employees/")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Employees — WPS Performance Tracker" },
      {
        name: "description",
        content: "Search, filter and manage the employees tracked in your organisation.",
      },
      { property: "og:title", content: "Employees — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Search, filter and manage the employees tracked in your organisation.",
      },
    ],
  }),
  component: EmployeeListPage,
});
