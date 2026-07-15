const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers ?? {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  login: (email_or_username: string) => request<{ user_id: string; profile_loaded: boolean }>('/api/users/login', {
    method: 'POST',
    body: JSON.stringify({ email_or_username }),
  }),
  profile: (userId: string) => request<import('../types/api').Profile>(`/api/profiles/${userId}`),
  dailyPlan: (payload: Record<string, unknown>) => request<import('../types/api').PlanResponse>('/api/plans/daily', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  customPlan: (payload: Record<string, unknown>) => request<import('../types/api').PlanResponse>('/api/plans/custom', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  feedback: (payload: Record<string, unknown>) => request<{ feedback_saved: boolean; profile_updated: boolean; updated_learning_summary: string; tags: string[] }>('/api/feedback', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  behaviorEvent: (payload: Record<string, unknown>) => request<{ recorded: boolean; duplicate: boolean; tags: string[]; updated_learning_summary: string }>('/api/behavior-events', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
  metrics: (userId: string) => request<import('../types/api').Metrics>(`/api/metrics/${userId}`),
};
