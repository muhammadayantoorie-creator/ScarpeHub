import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Automatically inject JWT Bearer Token if available in localStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('scrapehub_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Global response interceptor for handling 401 Unauthorized token expirations
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('scrapehub_token');
      localStorage.removeItem('scrapehub_user');
      if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// ── Auth Endpoints ──────────────────────────────
export const authAPI = {
  register: (name, email, password) => api.post('/api/auth/register', { name, email, password }),
  login: (email, password) => api.post('/api/auth/login', { email, password }),
  getCurrentUser: () => api.get('/api/auth/me'),
};

// ── Job Endpoints ───────────────────────────────
export const jobsAPI = {
  createJob: (jobData) => api.post('/api/jobs', jobData),
  listJobs: (skip = 0, limit = 100, status = null) => {
    const params = { skip, limit };
    if (status) params.job_status = status;
    return api.get('/api/jobs', { params });
  },
  getJob: (jobId) => api.get(`/api/jobs/${jobId}`),
  startJob: (jobId, jobConfig) => api.post(`/api/jobs/${jobId}/start`, jobConfig),
  deleteJob: (jobId) => api.delete(`/api/jobs/${jobId}`),
};

// ── Results Endpoints ───────────────────────────
export const resultsAPI = {
  getResults: (jobId, { page = 1, pageSize = 20, search = '', sortBy = 'id', order = 'asc' } = {}) => {
    const params = { page, page_size: pageSize, sort_by: sortBy, order };
    if (search) params.search = search;
    return api.get(`/api/jobs/${jobId}/results`, { params });
  },
  getSingleRecord: (jobId, recordId) => api.get(`/api/jobs/${jobId}/results/${recordId}`),
  deleteRecord: (jobId, recordId) => api.delete(`/api/jobs/${jobId}/results/${recordId}`),
};

// ── Export Endpoints ────────────────────────────
export const exportAPI = {
  getCSVUrl: (jobId) => {
    const token = localStorage.getItem('scrapehub_token');
    return `${API_BASE_URL}/api/jobs/${jobId}/export/csv${token ? `?token=${encodeURIComponent(token)}` : ''}`;
  },
  getJSONUrl: (jobId) => {
    const token = localStorage.getItem('scrapehub_token');
    return `${API_BASE_URL}/api/jobs/${jobId}/export/json${token ? `?token=${encodeURIComponent(token)}` : ''}`;
  },
  downloadCSV: async (jobId, filename) => {
    const defaultFilename = filename || `scrapehub_job_${jobId}_results.csv`;
    const response = await api.get(`/api/jobs/${jobId}/export/csv`, {
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'text/csv' }));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', defaultFilename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
  downloadJSON: async (jobId, filename) => {
    const defaultFilename = filename || `scrapehub_job_${jobId}_results.json`;
    const response = await api.get(`/api/jobs/${jobId}/export/json`, {
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', defaultFilename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

// ── Analytics Endpoints ─────────────────────────
export const analyticsAPI = {
  getDashboardAnalytics: () => api.get('/api/analytics/dashboard'),
  getJobAnalytics: (jobId) => api.get(`/api/analytics/jobs/${jobId}`),
};

export default api;
