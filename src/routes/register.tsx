import { createFileRoute } from "@tanstack/react-router";
import { RegisterPage } from "@/pages/Register";

export const Route = createFileRoute("/register")({
  ssr: false,
  component: RegisterPage,
});
