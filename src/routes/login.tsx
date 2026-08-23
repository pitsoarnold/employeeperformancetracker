import { createFileRoute } from "@tanstack/react-router";
import { LoginPage } from "@/pages/Login";

export const Route = createFileRoute("/login")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Sign in — WPS Employee Performance Tracker" },
      {
        name: "description",
        content: "Sign in to the WPS Employee Performance Tracker to manage evaluations.",
      },
      { property: "og:title", content: "Sign in — WPS Employee Performance Tracker" },
      {
        property: "og:description",
        content: "Sign in to the WPS Employee Performance Tracker to manage evaluations.",
      },
    ],
  }),
  component: LoginPage,
});
