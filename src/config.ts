export const API_BASE_URL =
  (import.meta.env["VITE_API_BASE_URL"] as string | undefined) ?? "http://localhost:8000/api";

// Mock mode is on by default so the UI works without the REST backend running.
// Set VITE_USE_MOCK=false once http://localhost:8000/api is available.
export const USE_MOCK = import.meta.env["VITE_USE_MOCK"] !== "false";

export const TOKEN_KEY = "wps_token";
export const USER_KEY = "wps_user";

export const APP_NAME = "WPS Performance Tracker";

export const DEPARTMENTS = [
  "Operations",
  "Sales",
  "Finance",
  "HR",
  "IT",
  "Marketing",
  "Other",
] as const;
