export type User = { id: number; email: string; company_name: string; is_demo: boolean };

export const FIELDS = [
  { name: "customer_name", label: "Customer" },
  { name: "phone", label: "Phone" },
  { name: "email", label: "Email" },
  { name: "address", label: "Address" },
  { name: "appliance", label: "Appliance" },
  { name: "make_model", label: "Make and model" },
  { name: "problem", label: "Problem" },
  { name: "urgency", label: "Urgency" },
  { name: "preferred_visit", label: "Preferred visit" },
] as const;

export type FieldName = (typeof FIELDS)[number]["name"];
export type Status = "needs_review" | "approved" | "rejected";

export type Job = Record<FieldName, string | null> & {
  id: number;
  status: Status;
  lat: number | null;
  lng: number | null;
  unclear_fields: FieldName[];
  decided_at: string | null;
  created_at: string;
};

export const STATUS_LABEL: Record<Status, string> = {
  needs_review: "To review",
  approved: "Approved",
  rejected: "Rejected",
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** Calls the API. Throws an ApiError with a message that is safe to show. */
export async function api<T>(path: string, method = "GET", body?: object): Promise<T> {
  const isFile = body instanceof FormData;
  const reply = await fetch(`/api${path}`, {
    method,
    headers: body && !isFile ? { "Content-Type": "application/json" } : undefined,
    body: isFile ? body : body && JSON.stringify(body),
  }).catch(() => {
    throw new ApiError(0, "The server cannot be reached. Check your connection and try again.");
  });
  if (!reply.ok) {
    const data = await reply.json().catch(() => null);
    throw new ApiError(reply.status, errorText(data?.detail));
  }
  return reply.status === 204 ? (undefined as T) : reply.json();
}

function errorText(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // The API lists each value it refused, with the field name last in "loc".
    const names = detail.map((item) => {
      const name = item.loc?.at(-1);
      return FIELDS.find((field) => field.name === name)?.label ?? String(name);
    });
    return `Check this value: ${names.join(", ").replaceAll("_", " ").toLowerCase()}.`;
  }
  return "Something went wrong on the server. Try again.";
}

export const messageOf = (error: unknown) =>
  error instanceof Error ? error.message : "Something went wrong. Try again.";
