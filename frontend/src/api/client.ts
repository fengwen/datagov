/** Minimal typed API client. In dev, same-origin paths go through the Vite proxy. */

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export interface HealthResponse {
  status: string;
  service: string;
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
  }
  return (await response.json()) as T;
}

export const getHealth = (): Promise<HealthResponse> => apiGet<HealthResponse>("/health");
