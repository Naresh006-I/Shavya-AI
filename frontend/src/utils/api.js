const API_BASE = '';

export function getToken() {
  return localStorage.getItem('agreecrop_token') || '';
}

export function setAuth(token, user) {
  if (token) localStorage.setItem('agreecrop_token', token);
  else localStorage.removeItem('agreecrop_token');

  if (user) localStorage.setItem('agreecrop_user', JSON.stringify(user));
  else localStorage.removeItem('agreecrop_user');
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('agreecrop_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiFetch(path, options = {}, _retried = false) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && !_retried && !path.startsWith('/api/auth/login')) {
    // Clear stale/expired token and retry once cleanly without auth header
    setAuth('', null);
    const retryHeaders = new Headers(options.headers || {});
    if (!(options.body instanceof FormData) && !retryHeaders.has('Content-Type')) {
      retryHeaders.set('Content-Type', 'application/json');
    }
    const retryRes = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: retryHeaders,
    });
    if (retryRes.ok) {
      return retryRes.json();
    }
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json();
}
