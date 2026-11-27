// Cookie helper to retrieve CSRF token
export function getCookie(name) {
    const match = document.cookie.match(new RegExp('(^|;\\s*)(' + name + ')=([^;]*)'));
    return match ? decodeURIComponent(match[3]) : null;
}
const API_BASE = '/api/v1';
export async function apiRequest(endpoint, options = {}) {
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
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers,
        credentials: 'include', // Automatically sends and receives httpOnly auth cookies
    });
    if (!response.ok) {
        let errorDetail = 'An unexpected error occurred.';
        try {
            const errorJson = await response.json();
            errorDetail = errorJson.message || errorJson.detail?.message || errorJson.detail || JSON.stringify(errorJson);
        }
        catch {
            errorDetail = `HTTP ${response.status}: ${response.statusText}`;
        }
        throw new Error(errorDetail);
    }
    // If response is empty (e.g. 204 or logout)
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/json')) {
        return (await response.json());
    }
    return (await response.text());
}
