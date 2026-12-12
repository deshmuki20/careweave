const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "https://careweave-qkxl.onrender.com/api/v1"
).replace(/\/+$/, "");
export function getGuestId(): string {
  if (typeof window === "undefined") {
    return "server-guest";
  }

  let id = localStorage.getItem("careweave_guest_id");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("careweave_guest_id", id);
  }

  return id;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return localStorage.getItem("careweave_token");
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") {
    return;
  }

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

  headers.set("X-Guest-ID", getGuestId());

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const res = await fetch(`${API_BASE}${normalizedPath}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const responseText = await res.text();
  let data: unknown = null;

  try {
    data = responseText ? JSON.parse(responseText) : null;
  } catch {
    data = { detail: responseText };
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

