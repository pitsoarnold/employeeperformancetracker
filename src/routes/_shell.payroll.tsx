import { createFileRoute } from "@tanstack/react-router";
import { PayrollPage } from "@/pages/Payroll";

export const Route = createFileRoute("/_shell/payroll")({
  component: PayrollPage,
});
