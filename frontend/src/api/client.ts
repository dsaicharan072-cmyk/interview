// Cookie helper to retrieve CSRF token
export function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp('(^|;\\s*)(' + name + ')=([^;]*)'));
  return match ? decodeURIComponent(match[3]) : null;
}

const API_BASE = '/api/v1';

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers || {});
  
  // Attach CSRF token on mutating requests if present in cookies
  if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(options.method?.toUpperCase() || 'GET')) {
    const csrfToken = getCookie('csrf_token');
    if (csrfToken && !headers.has('X-CSRF-Token')) {
      headers.set('X-CSRF-Token', csrfToken);
    }
  }

  // Ensure JSON content type unless body is FormData
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
    credentials: 'include', // Automatically sends and receives httpOnly auth cookies
  });

  // If request failed with 401 Unauthorized, attempt transparent session refresh via refresh_token cookie
  if (
    response.status === 401 &&
    !endpoint.includes('/auth/login') &&
    !endpoint.includes('/auth/refresh') &&
    !endpoint.includes('/auth/logout')
  ) {
    try {
      const refreshResponse = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      });
      if (refreshResponse.ok) {
        // Token refreshed successfully; retry original request with updated cookies & CSRF
        const retryHeaders = new Headers(options.headers || {});
        const newCsrf = getCookie('csrf_token');
        if (newCsrf && ['POST', 'PUT', 'DELETE', 'PATCH'].includes(options.method?.toUpperCase() || 'GET')) {
          retryHeaders.set('X-CSRF-Token', newCsrf);
        }
        if (options.body && !(options.body instanceof FormData) && !retryHeaders.has('Content-Type')) {
          retryHeaders.set('Content-Type', 'application/json');
        }
        response = await fetch(`${API_BASE}${endpoint}`, {
          ...options,
          headers: retryHeaders,
          credentials: 'include',
        });
      }
    } catch {
      // If refresh attempt throws, proceed to normal error handling
    }
  }

  if (!response.ok) {
    let errorDetail = 'An unexpected error occurred.';
    let parsedJson: any = null;
    try {
      parsedJson = await response.json();
      if (typeof parsedJson.detail === 'string') {
        errorDetail = parsedJson.detail;
      } else if (parsedJson.message) {
        errorDetail = parsedJson.message;
      } else if (parsedJson.detail?.message) {
        errorDetail = parsedJson.detail.message;
      } else if (parsedJson.detail?.errors && Array.isArray(parsedJson.detail.errors)) {
        errorDetail = parsedJson.detail.errors.join(', ');
      } else {
        errorDetail = JSON.stringify(parsedJson.detail || parsedJson);
      }
    } catch {
      errorDetail = `HTTP ${response.status}: ${response.statusText}`;
    }
    const err: any = new Error(errorDetail);
    err.status = response.status;
    if (parsedJson) {
      err.detail = parsedJson.detail;
      err.data = parsedJson;
    }
    throw err;
  }

  // If response is empty (e.g. 204 or logout)
  const contentType = response.headers.get('content-type');
  if (contentType && contentType.includes('application/json')) {
    return (await response.json()) as T;
  }
  return (await response.text()) as unknown as T;
}
