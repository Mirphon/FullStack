export type User = { id: number; name: string; email: string };
type Session = { access_token: string; user: User };

let accessToken = '';
let refreshPromise: Promise<Session> | null = null;

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      ...options,
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}), ...options.headers },
    });
  } catch {
    throw new ApiError('Сервер недоступен. Проверьте подключение и повторите попытку.', 0);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const fields = data.errors?.map((item: { message: string }) => item.message).join('. ');
    throw new ApiError(fields || data.detail || 'Не удалось выполнить запрос.', response.status);
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function clearSession() {
  accessToken = '';
  window.dispatchEvent(new Event('session-ended'));
}

export function refreshSession(): Promise<Session> {
  if (!refreshPromise) {
    refreshPromise = request<Session>('/auth/refresh', { method: 'POST' })
      .then(session => { accessToken = session.access_token; return session; })
      .catch(error => { if (error instanceof ApiError && error.status === 401) clearSession(); throw error; })
      .finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  try { return await request<T>(path, options); }
  catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    await refreshSession();
    return request<T>(path, options);
  }
}

export async function signIn(registration: boolean, data: { name?: string; email: string; password: string }) {
  const session = await request<Session>(`/auth/${registration ? 'register' : 'login'}`, { method: 'POST', body: JSON.stringify(data) });
  accessToken = session.access_token;
  return session.user;
}

export async function signOut() {
  if (refreshPromise) await refreshPromise.catch(() => undefined);
  await request('/auth/logout', { method: 'POST' });
  clearSession();
}
