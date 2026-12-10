import axios from 'axios';

const API_BASE =
    import.meta.env.VITE_API_URL ||
    (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '/api/v1');

export function getAuthToken() {
    return sessionStorage.getItem('access_token');
}

export function getRefreshToken() {
    return sessionStorage.getItem('refresh_token');
}

export function setAuthTokens(access, refresh) {
    if (access) {
        sessionStorage.setItem('access_token', access);
    }
    if (refresh) {
        sessionStorage.setItem('refresh_token', refresh);
    }
}

export function clearAuthTokens() {
    sessionStorage.removeItem('access_token');
    sessionStorage.removeItem('refresh_token');
    // Clean up any legacy keys from previous versions
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('token');
}

const apiClient = axios.create({
    baseURL: API_BASE,
    timeout: 10000,
    headers: {
        'Content-Type': 'application/json',
    },
});

apiClient.interceptors.request.use(
    (config) => {
        const token = getAuthToken();
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Single-flight refresh mutex to prevent race conditions with refresh token rotation
let refreshPromise = null;

apiClient.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config;
        if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
            originalRequest._retry = true;
            if (!refreshPromise) {
                refreshPromise = refreshToken().finally(() => {
                    refreshPromise = null;
                });
            }
            const refreshed = await refreshPromise;
            if (refreshed) {
                originalRequest.headers['Authorization'] = `Bearer ${getAuthToken()}`;
                return apiClient(originalRequest);
            }
            throw new Error('Session expirée. Veuillez vous reconnecter.');
        }
        return Promise.reject(error);
    }
);

// Backward-compatible wrapper around apiClient
export async function apiRequest(endpoint, options = {}) {
    const { method = 'GET', body, ...restOptions } = options;
    let parsedBody = body;
    if (typeof body === 'string') {
        try {
            parsedBody = JSON.parse(body);
        } catch {
            parsedBody = undefined;
        }
    }
    const response = await apiClient({
        url: endpoint,
        method,
        data: parsedBody,
        ...restOptions,
    });
    return {
        ok: response.status >= 200 && response.status < 300,
        json: async () => response.data,
        ...response,
    };
}

export async function refreshToken() {
    const refresh = getRefreshToken();
    if (!refresh) return false;

    try {
        const response = await axios.post(
            `${API_BASE}/auth/refresh/`,
            { refresh },
            { timeout: 10000 }
        );
        if (response.status === 200 && response.data?.access) {
            setAuthTokens(response.data.access, response.data.refresh || refresh);
            return true;
        }
    } catch {
        // Silent fail-secure: clear tokens without logging sensitive headers
    }

    clearAuthTokens();
    return false;
}

export { API_BASE, apiClient };
