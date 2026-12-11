const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL ||
  (process.env.NODE_ENV === "production"
    ? "https://careweave-qkx1.onrender.com/api/v1"
    : "http://localhost:8000/api/v1")
).replace(/\/+$/, "");

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("careweave_token");
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;

  if (token) {
    localStorage.setItem("careweave_token", token);
  } else {
    localStorage.removeItem("careweave_token");
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  if (
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    // Network failure, DNS error, or a CORS block (browsers hide the reason).
    throw new Error(
      `Cannot reach the CareWeave server (${API_BASE}). It may be waking up — wait about a minute and try again.`
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  let data: unknown = null;

  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const errObj = data as { detail?: string } | null;
    throw new Error(
      errObj?.detail || `Request failed with status ${res.status}`
    );
  }

  return data as T;
}

export function getApiBaseUrl(): string {
  return API_BASE;
}
