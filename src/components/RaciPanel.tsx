import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api, queryKeys } from "@/services/api";
import type { RaciCode, RaciStage } from "@/types";

const CODE_CLASSES: Record<RaciCode, string> = {
  R: "bg-green-500/10 text-green-700 border-green-500/30",
  A: "bg-blue-500/10 text-blue-700 border-blue-500/30",
  C: "bg-amber-500/10 text-amber-700 border-amber-500/30",
  I: "bg-muted text-muted-foreground border-border",
};

export function RaciPanel({
  stage,
  role,
  title = "RACI responsibilities",
}: {
  stage: RaciStage;
  role: string | null;
  title?: string;
}) {
  const [open, setOpen] = useState(false);
  const rows = useQuery({
    queryKey: queryKeys.raciStage(stage),
    queryFn: () => api.getRaciForStage(stage),
  });
  const current = rows.data?.find((row) => row.role === role);

  return (
    <Card className="p-4">
      {current ? (
        <p className="mb-3 text-sm">
          <span className="font-semibold">Your RACI role:</span>{" "}
          {current.code ?? "—"} — {current.responsibility}
        </p>
      ) : null}
      <Button type="button" variant="ghost" size="sm" onClick={() => setOpen((value) => !value)}>
        {title}
        {open ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
      </Button>
      {open ? (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-border border-b">
                <th className="py-2 pr-4">Role</th>
                <th className="py-2 pr-4">Code</th>
                <th className="py-2">Responsibility</th>
              </tr>
            </thead>
            <tbody>
              {(rows.data ?? []).map((row) => (
                <tr key={row.role} className="border-border border-b last:border-0">
                  <td className="py-2 pr-4 capitalize">{row.role}</td>
                  <td className="py-2 pr-4">
                    {row.code ? (
                      <span className={`inline-flex min-w-7 justify-center rounded border px-2 py-0.5 font-semibold ${CODE_CLASSES[row.code]}`}>
                        {row.code}
                      </span>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="py-2">{row.responsibility}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </Card>
  );
}
