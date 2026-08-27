# EMPLOYEE PERFORMANCE TRACKER

WPS Employee Performance Tracker
A lightweight desktop-style web application that replaces the Excel performance evaluation spreadsheet. It maintains the nine‑dimension evaluation framework, automates scoring, tracks history, and provides a professional dashboard and PDF reports.

Features
Employee Profiles – Store name, email, department, and job title.

Evaluations – Nine‑dimension scoring (1–5) with comments and automatic weighted average.

Dashboard – Total employees, average score, evaluation count, and department breakdown.

History – Full evaluation history per employee.

PDF Reports – Generate downloadable evaluation reports.

Authentication – JWT‑based login with password hashing.

Data Persistence – SQLite database with automatic backups.

Audit Trail – Created/updated timestamps and soft deletes.

Tech Stack
Layer	Technology
Frontend	React, Vite, TypeScript, Tailwind CSS, TanStack Router, TanStack Query
Backend	FastAPI, SQLAlchemy, SQLite, Pydantic
Auth	JWT (python‑jose), bcrypt
Testing	Playwright, pytest (optional)
## Overall Requirements
- All data comes from a REST API at base URL http://localhost:8000/api (configurable via a single constant in src/config.ts).
- Use axios (or fetch) inside an API client module (src/services/api.ts) that handles:
  - Base URL, JSON headers, and Authorization header with Bearer token from localStorage.
  - Automatic error extraction from response (message field).
  - Token storage: after login, store JWT in localStorage under key "wps_token". On app load, if token exists, redirect to dashboard; otherwise show login.
- Use React Context for auth state (user info, token, login, logout).
- Use React Query (TanStack Query) for data fetching, caching, and mutations, or simple useEffect + state if you prefer.
- All routes are protected except /login.

## Navigation & Layout
- Desktop-first layout with a fixed left sidebar (width ~240px), top bar (height ~56px), and main content area with padding.
- Sidebar links:
  - Dashboard (icon: layout-dashboard)
  - Employees (icon: users)
  - Divider
  - Logout (icon: log-out) at bottom
- Top bar shows the current page title on the left, and on the right: app name "WPS Performance Tracker" and the logged-in user's name/email with a small avatar circle.
- Main content area uses a light gray background (#f8fafc) with white cards (rounded-lg, shadow-sm) for content sections.
- Responsive: on small screens (<768px), sidebar collapses to a hamburger menu overlay.
- Use lucide-react icons for all UI icons.
- Use shadcn/ui components if available (Button, Input, Label, Card, Table, Dialog, Select, Textarea, Avatar, Badge, Tabs, etc.). If not, build equivalent with Tailwind.

## UI Style
- Color palette: primary blue (#2563eb), hover (#1d4ed8), success green (#16a34a), warning amber (#d97706), danger red (#dc2626).
- Font: Inter, system-ui, sans-serif.
- Cards have white background, border border-slate-200, shadow-sm, rounded-lg, padding 1.5rem.
- Tables have striped rows (odd:bg-white, even:bg-slate-50), header bg-slate-100, text-left, border-b.
- Buttons: primary solid blue, secondary outline, destructive solid red, all rounded-md.
- Forms: labels above inputs, required fields marked with asterisk, error text below field in red text-sm.
- Empty states: show an icon and a message with a call-to-action button when no data exists.

## API Endpoints (all use Bearer token except /auth/login)
- POST /api/auth/login  body: { email: string, password: string } -> returns { token: string, user: { id, name, email, role } }
- GET /api/employees -> returns array of Employee objects
- POST /api/employees -> create employee, returns created Employee
- GET /api/employees/:id -> returns Employee detail
- PUT /api/employees/:id -> update employee
- DELETE /api/employees/:id -> delete employee (soft delete or archive)
- POST /api/evaluations -> create evaluation for an employee, body: { employee_id, evaluation_date, dimensions: [{ dimension_name, score, comment? }], overall_comment? } -> returns Evaluation
- GET /api/employees/:id/evaluations -> returns array of Evaluation summaries for that employee
- GET /api/evaluations/:id -> returns full Evaluation detail (with dimension scores)
- GET /api/dashboard/summary -> returns { total_employees, average_score, evaluation_count, department_breakdown: [{ department, average_score, employee_count }] }
- GET /api/reports/:evaluation_id -> returns PDF file (binary) or a URL to download; for now, just show a button that calls this endpoint and downloads the file.

## Data Models
Employee:
{
  id: string,
  name: string,
  email: string,
  department: string,
  job_title: string,
  created_at: string,
  updated_at: string
}

Evaluation:
{
  id: string,
  employee_id: string,
  evaluation_date: string,
  overall_score: number, // 1-5, calculated by backend as weighted average of dimensions
  overall_percentage: number, // overall_score * 20, calculated by backend
  overall_comment?: string,
  dimensions: DimensionScore[],
  created_by: string,
  created_at: string
}

DimensionScore:
{
  id: string,
  evaluation_id: string,
  dimension_name: string,
  score: number, // 1-5
  comment?: string,
  weight: number // default 1, used for weighted average
}

## Nine Dimensions (hardcode in src/constants/dimensions.ts)
Use the following nine dimensions exactly as named (weights equal to 1 by default):

1. Outcomes and Impact
2. Communication and responsiveness
3. Collaboration and team Engagement
4. Use of Digital Tools
5. Autonomy and self Management
6. Growth, feedback and Next Steps
7. Problem Solving skills
8. Decisions Making skills
9. adaptability to change

Each dimension has:
- `name`: the exact string above
- `description`: a short one-sentence description (generic if not provided)
- `weight`: 1

The overall score is the weighted average (sum(score * weight) / sum(weights)). The frontend should display a live preview of this average as the user fills the form. It should also display the overall percentage (average * 20) as a second read-only field.

## Pages Detail

### 1. Login Page (/login)
- Centered card (max-width 400px) on gradient background (light blue to white).
- App logo/name at top, then email and password fields, "Sign in" button.
- Validation: email required and valid format, password required min 6 characters.
- On submit, call POST /auth/login, store token, set user in context, redirect to /dashboard.
- Show error message from API in a red alert box above the button.
- Add "Demo credentials" hint text in small muted text (e.g., admin@wps.local / password) for easy testing.

### 2. Dashboard (/dashboard)
- Fetch GET /dashboard/summary on mount.
- Show a row of 3 stat cards:
  - Total Employees
  - Average Overall Score (1-5 with one decimal)
  - Total Evaluations
- Below, show a bar chart (use recharts) of department_breakdown: x-axis department, y-axis average_score, with a tooltip. If recharts is not available, display a table.
- Also show a table "Recent Evaluations" from GET /employees?limit=5 or simulated; if not available, show latest 5 from all evaluations.
- Provide quick action buttons: "Add Employee" (link to /employees/new) and "Start Evaluation" (link to /employees).

### 3. Employee List (/employees)
- Fetch GET /employees on mount.
- Toolbar above table:
  - Search input (filters by name, email, department, job_title) live.
  - Department filter dropdown (populated from data).
  - "Add Employee" primary button (top right).
- Table columns: Name (with avatar initial), Department, Job Title, Latest Score (from latest evaluation if available, else "—"), Actions (View/Edit/Delete).
- Pagination: simple client-side pagination 10 per page with prev/next.
- Clicking a row or "View" navigates to /employees/:id.
- "Delete" opens a confirmation dialog; on confirm call DELETE /employees/:id and refetch list.

### 4. Employee Detail (/employees/:id)
- Fetch GET /employees/:id and GET /employees/:id/evaluations in parallel.
- Header card: avatar with initials, name, email, department badge, job title, created date, and action buttons: "Edit" (opens edit dialog or navigates to /employees/:id/edit) and "New Evaluation" (navigates to /employees/:id/evaluate).
- Below, show a table of evaluation history:
  - Date, Overall Score (as a colored badge: >=4 green, 3-3.9 amber, <3 red), Overall Percentage, Created By, Actions (View Evaluation Detail).
- Clicking a history row opens a dialog or navigates to /evaluations/:id to show full evaluation details (read-only).
- Add a "Back to Employees" link at top.

### 5. Evaluation Form (/employees/:id/evaluate)
- Fetch employee basic info (GET /employees/:id) to show name and department at top.
- Show the nine dimensions as a list of cards or a table, each with:
  - Dimension name and description
  - Five radio buttons or a select (1 = Poor, 2 = Below Average, 3 = Meets Expectations, 4 = Exceeds Expectations, 5 = Outstanding)
  - Optional comment textarea (max 500 chars)
- At the bottom, a live "Overall Score" preview (weighted average, 1-5) and "Overall Percentage" (average * 20) that update as scores change.
- Overall comment textarea (optional, max 1000 chars)
- Evaluation date field (date input, default today)
- Submit button "Save Evaluation".
- Validation:
  - All nine dimension scores required (1-5).
  - Comments optional but if present max lengths enforced.
  - Evaluation date required, not in future.
- On submit, call POST /evaluations with payload: { employee_id, evaluation_date, dimensions: [{ dimension_name, score, comment? }], overall_comment? }.
- On success, redirect to /employees/:id and show a success toast.
- On error, show error message in red alert.

### 6. Evaluation Detail (/evaluations/:id) - Read-only view
- Fetch GET /evaluations/:id.
- Show evaluation header: employee name (link to employee detail), evaluation date, overall score badge (1-5), overall percentage badge.
- Show a table of dimensions: name, weight, score (1-5), comment.
- Show overall comment if present.
- Button "Download PDF Report" which calls GET /reports/:id and triggers a file download (using axios with responseType blob).
- Button "Back" to employee detail or history.

### 7. Add/Edit Employee (dialog or page /employees/new and /employees/:id/edit)
- If using page, reuse a form component. Fields:
  - Full Name (required, min 2 chars)
  - Email (required, valid email)
  - Department (required, select from a predefined list: Operations, Sales, Finance, HR, IT, Marketing, Other)
  - Job Title (required, min 2 chars)
- Validation as above.
- On submit, call POST /employees or PUT /employees/:id accordingly, then navigate to employee detail or list.
- Show error/success messages.

## Components to Create
- `ProtectedRoute` wrapper for all routes except /login (checks auth context, redirect to /login if no token).
- `Sidebar` and `Topbar` layout components.
- `StatCard` for dashboard stats.
- `EmployeeTable` reusable table with sorting/searching.
- `ScoreBadge` component that renders a colored badge based on score (>=4 green, 3-3.9 amber, <3 red).
- `DimensionScoreInput` for evaluation form.
- `ConfirmationDialog` for delete actions.
- `Toast` or use shadcn Sonner for success/error notifications.

## File Structure (suggested)
src/
  main.tsx
  App.tsx (router setup)
  config.ts (API_BASE_URL)
  constants/dimensions.ts
  services/api.ts
  context/AuthContext.tsx
  components/
    layout/Sidebar.tsx
    layout/Topbar.tsx
    ProtectedRoute.tsx
    StatCard.tsx
    ScoreBadge.tsx
    EmployeeTable.tsx
    ConfirmationDialog.tsx
    DimensionScoreInput.tsx
  pages/
    Login.tsx
    Dashboard.tsx
    EmployeeList.tsx
    EmployeeDetail.tsx
    EmployeeForm.tsx (add/edit)
    EvaluationForm.tsx
    EvaluationDetail.tsx

## Important Notes
- Use TypeScript interfaces for all data models.
- Do not hardcode any real data; use API calls for everything.
- For development preview without backend, you may include a mock mode controlled by env variable VITE_USE_MOCK=true that returns fake data, but default to real API calls.
- Ensure all forms have proper labels, focus states, and keyboard accessibility.
- Add loading skeletons/spinners while fetching data.
- Add a 404 page for unknown routes with a link back to dashboard.
- Export the final project as a Vite project.

This project was built with [Lovable](https://lovable.dev).

**Live app**: https://employeepeformancetracker.lovable.app

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/0b905c94-34a2-402c-8887-10bdb3d43c83).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
