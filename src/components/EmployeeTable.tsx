import { useMemo, useState } from "react";
import { Link, useNavigate } from "@tanstack/react-router";
import { ArrowUpDown, Eye, Pencil, Trash2, UserPlus, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScoreBadge } from "@/components/ScoreBadge";
import { EmptyState } from "@/components/EmptyState";
import { Skeleton } from "@/components/ui/skeleton";
import type { Employee } from "@/types";

const PAGE_SIZE = 10;
type SortKey = "name" | "department" | "job_title";

interface EmployeeTableProps {
  employees: Employee[];
  loading?: boolean;
  onDelete: (employee: Employee) => void;
  role?: string | null;
}

export function EmployeeTable({ employees, loading, onDelete, role }: EmployeeTableProps) {
  const canManage = role === "admin" || role === "hr";
  const canDelete = role === "admin" || role === "hr";
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [department, setDepartment] = useState("all");
  const [sortKey, setSortKey] = useState<SortKey>("name");
  const [sortAsc, setSortAsc] = useState(true);
  const [page, setPage] = useState(1);

  const departments = useMemo(
    () => [...new Set(employees.map((e) => e.department).filter(Boolean))].sort(),
    [employees],
  );

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    const rows = employees.filter((employee) => {
      const matchesTerm =
        !term ||
        [employee.name, employee.email, employee.department, employee.job_title]
          .join(" ")
          .toLowerCase()
          .includes(term);
      const matchesDept = department === "all" || employee.department === department;
      return matchesTerm && matchesDept;
    });
    return rows.sort((a, b) => {
      const result = (a[sortKey] ?? "").localeCompare(b[sortKey] ?? "");
      return sortAsc ? result : -result;
    });
  }, [employees, search, department, sortKey, sortAsc]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const currentPage = Math.min(page, totalPages);
  const rows = filtered.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE);

  function toggleSort(key: SortKey) {
    if (key === sortKey) setSortAsc(!sortAsc);
    else {
      setSortKey(key);
      setSortAsc(true);
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="space-y-1.5">
            <Label htmlFor="employee-search">Search</Label>
            <Input
              id="employee-search"
              placeholder="Name, email, department…"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
              }}
              className="sm:w-72"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="employee-department">Department</Label>
            <Select
              value={department}
              onValueChange={(value) => {
                setDepartment(value);
                setPage(1);
              }}
            >
              <SelectTrigger id="employee-department" className="sm:w-48">
                <SelectValue placeholder="All departments" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All departments</SelectItem>
                {departments.map((dept) => (
                  <SelectItem key={dept} value={dept}>
                    {dept}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
        {canManage ? (
          <Button asChild>
            <Link to="/employees/new">
              <UserPlus className="size-4" />
              Add Employee
            </Link>
          </Button>
        ) : null}
      </div>

      <div className="border-border overflow-hidden rounded-lg border">
        <Table>
          <TableHeader className="bg-muted">
            <TableRow>
              <TableHead>
                <button
                  type="button"
                  onClick={() => toggleSort("name")}
                  className="flex items-center gap-1 font-medium"
                >
                  Name <ArrowUpDown className="size-3" />
                </button>
              </TableHead>
              <TableHead>
                <button
                  type="button"
                  onClick={() => toggleSort("department")}
                  className="flex items-center gap-1 font-medium"
                >
                  Department <ArrowUpDown className="size-3" />
                </button>
              </TableHead>
              <TableHead>
                <button
                  type="button"
                  onClick={() => toggleSort("job_title")}
                  className="flex items-center gap-1 font-medium"
                >
                  Job Title <ArrowUpDown className="size-3" />
                </button>
              </TableHead>
              <TableHead>Latest Score</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading
              ? Array.from({ length: 5 }).map((_, index) => (
                  <TableRow key={index}>
                    <TableCell colSpan={5}>
                      <Skeleton className="h-6 w-full" />
                    </TableCell>
                  </TableRow>
                ))
              : rows.map((employee) => (
                  <TableRow
                    key={employee.id}
                    className="odd:bg-card even:bg-muted/40 cursor-pointer"
                    onClick={() => navigate({ to: "/employees/$id", params: { id: employee.id } })}
                  >
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <span className="bg-primary/10 text-primary flex size-8 items-center justify-center rounded-full text-xs font-semibold">
                          {employee.name.charAt(0).toUpperCase()}
                        </span>
                        <div className="leading-tight">
                          <p className="font-medium">{employee.name}</p>
                          <p className="text-muted-foreground text-xs">{employee.email}</p>
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>{employee.department}</TableCell>
                    <TableCell>{employee.job_title}</TableCell>
                    <TableCell>
                      <ScoreBadge score={employee.latest_score ?? null} />
                    </TableCell>
                    <TableCell onClick={(event) => event.stopPropagation()}>
                      <div className="flex justify-end gap-1">
                        <Button variant="ghost" size="icon" asChild title="View">
                          <Link to="/employees/$id" params={{ id: employee.id }}>
                            <Eye className="size-4" />
                          </Link>
                        </Button>
                        {canManage ? (
                          <Button variant="ghost" size="icon" asChild title="Edit">
                            <Link to="/employees/$id/edit" params={{ id: employee.id }}>
                              <Pencil className="size-4" />
                            </Link>
                          </Button>
                        ) : null}
                        {canDelete ? (
                          <Button
                            variant="ghost"
                            size="icon"
                            title="Delete"
                            className="text-destructive hover:text-destructive"
                            onClick={() => onDelete(employee)}
                          >
                            <Trash2 className="size-4" />
                          </Button>
                        ) : null}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
          </TableBody>
        </Table>
        {!loading && rows.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No employees found"
            description="Adjust your filters or add your first employee to get started."
            action={
              <Button asChild>
                <Link to="/employees/new">
                  <UserPlus className="size-4" />
                  Add Employee
                </Link>
              </Button>
            }
          />
        ) : null}
      </div>

      {filtered.length > PAGE_SIZE ? (
        <div className="flex items-center justify-between text-sm">
          <p className="text-muted-foreground">
            Page {currentPage} of {totalPages} · {filtered.length} employees
          </p>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === 1}
              onClick={() => setPage(currentPage - 1)}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage === totalPages}
              onClick={() => setPage(currentPage + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
