import type { BookingResult, CancelResult, FitnessClass, Member } from "../types";

const BASE_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, memberId?: number, method: "GET" | "POST" = "GET"): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers: memberId ? { "X-Member-Id": String(memberId) } : undefined,
    });
  } catch {
    throw new ApiError("Cannot reach the FitSlot server. Check that the API is running.", "NETWORK");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(
      body?.error?.message ?? "Something went wrong. Please try again.",
      body?.error?.code ?? "UNKNOWN",
    );
  }
  return (await response.json()) as T;
}

export const api = {
  members: () => request<Member[]>("/members"),
  classes: (memberId: number) => request<FitnessClass[]>("/classes", memberId),
  book: (classId: number, memberId: number) =>
    request<BookingResult>(`/classes/${classId}/book`, memberId, "POST"),
  cancel: (classId: number, memberId: number) =>
    request<CancelResult>(`/classes/${classId}/cancel`, memberId, "POST"),
};
