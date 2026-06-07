const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

/**
 * Core API client — handles auth headers, token refresh, and error normalization.
 */
class ApiClient {
  constructor() {
    this.baseUrl = API_BASE;
  }

  getAccessToken() {
    return localStorage.getItem('access_token');
  }

  getRefreshToken() {
    return localStorage.getItem('refresh_token');
  }

  setTokens(access, refresh) {
    localStorage.setItem('access_token', access);
    localStorage.setItem('refresh_token', refresh);
  }

  clearTokens() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  }

  async request(endpoint, options = {}) {
    const { auth = false, ...fetchOptions } = options;
    const url = `${this.baseUrl}${endpoint}`;

    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    };

    if (auth) {
      const token = this.getAccessToken();
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
    }

    let response = await fetch(url, {
      ...fetchOptions,
      headers,
    });

    // If 401 and we have a refresh token, try refreshing
    if (response.status === 401 && auth && this.getRefreshToken()) {
      const refreshed = await this.tryRefresh();
      if (refreshed) {
        headers['Authorization'] = `Bearer ${this.getAccessToken()}`;
        response = await fetch(url, { ...fetchOptions, headers });
      }
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      const message = this._formatError(error, response.status);
      throw new ApiError(message, response.status);
    }

    return response.json();
  }

  async tryRefresh() {
    try {
      const response = await fetch(`${this.baseUrl}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: this.getRefreshToken() }),
      });

      if (!response.ok) {
        this.clearTokens();
        return false;
      }

      const data = await response.json();
      this.setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      this.clearTokens();
      return false;
    }
  }

  // ── Error Formatting ──────────────────────────────────────────────────

  _formatError(error, status) {
    // FastAPI returns 422 validation errors as: {"detail": [{...}, {...}]}
    if (status === 422 && Array.isArray(error.detail)) {
      return error.detail
        .map((e) => {
          const field = e.loc?.join('.') || 'unknown';
          return `${field}: ${e.msg}`;
        })
        .join('; ');
    }

    // Standard error with detail string
    if (error.detail && typeof error.detail === 'string') {
      return error.detail;
    }

    // Fallback
    return `Request failed with status ${status}`;
  }

  // ── Convenience Methods ──────────────────────────────────────────────

  get(endpoint, auth = false) {
    return this.request(endpoint, { method: 'GET', auth });
  }

  post(endpoint, body, auth = false) {
    return this.request(endpoint, {
      method: 'POST',
      body: JSON.stringify(body),
      auth,
    });
  }

  patch(endpoint, body, auth = false) {
    return this.request(endpoint, {
      method: 'PATCH',
      body: JSON.stringify(body),
      auth,
    });
  }

  delete(endpoint, auth = false) {
    return this.request(endpoint, { method: 'DELETE', auth });
  }
}

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

// Singleton instance
const api = new ApiClient();
export default api;
export { ApiError };
