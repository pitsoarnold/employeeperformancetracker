import { createFileRoute } from "@tanstack/react-router";
import { DashboardPage } from "@/pages/Dashboard";

export const Route = createFileRoute("/_shell/dashboard")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Dashboard — WPS Performance Tracker" },
      {
        name: "description",
        content: "Headcount, average evaluation scores and departmental performance at a glance.",
      },
      { property: "og:title", content: "Dashboard — WPS Performance Tracker" },
      {
        property: "og:description",
        content: "Headcount, average evaluation scores and departmental performance at a glance.",
      },
    ],
  }),
  component: DashboardPage,
});
