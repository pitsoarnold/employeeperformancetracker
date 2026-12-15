import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Card } from "@/components/ui/card";
import { ConfirmationDialog } from "@/components/ConfirmationDialog";
import { EmployeeTable } from "@/components/EmployeeTable";
import { api, queryKeys } from "@/services/api";
import type { Employee } from "@/types";
import { useAuth } from "@/context/AuthContext";

export function EmployeeListPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [target, setTarget] = useState<Employee | null>(null);

  const employees = useQuery({ queryKey: queryKeys.employees, queryFn: api.listEmployees });

  const remove = useMutation({
    mutationFn: (id: string) => api.deleteEmployee(id),
    onSuccess: async () => {
      toast.success("Employee removed");
      setTarget(null);
      await queryClient.invalidateQueries({ queryKey: queryKeys.employees });
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : "Delete failed"),
  });

  return (
    <div className="space-y-6">
      {employees.isError ? (
        <div className="border-destructive/30 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
          {employees.error instanceof Error ? employees.error.message : "Failed to load employees"}
        </div>
      ) : null}

      <Card className="p-6">
        <EmployeeTable
          employees={employees.data ?? []}
          loading={employees.isLoading}
          onDelete={setTarget}
          role={user?.role ?? null}
        />
      </Card>

      <ConfirmationDialog
        open={Boolean(target)}
        onOpenChange={(open) => !open && setTarget(null)}
        title="Delete employee?"
        description={`${target?.name ?? "This employee"} will be archived and removed from the list.`}
        confirmLabel="Delete"
        loading={remove.isPending}
        onConfirm={() => target && remove.mutate(target.id)}
      />
    </div>
  );
}
