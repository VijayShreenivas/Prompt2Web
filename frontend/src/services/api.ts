import axios from 'axios';
import { API_BASE_URL } from '@/constants';

// ── Axios Instance ────────────────────────────────────────────────────────────
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120_000,
  headers: { 'Content-Type': 'application/json' },
});

// ── Request Interceptor ───────────────────────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    // Future: attach auth token here
    // const token = localStorage.getItem('auth_token');
    // if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  },
  (error) => Promise.reject(error),
);

// ── Response Interceptor ──────────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred';
    return Promise.reject(new Error(message));
  },
);

// ── Type Definitions ──────────────────────────────────────────────────────────
export interface FileItem {
  path: string;
  content: string;
  language: string | null;
}

export interface Project {
  id: string;
  status: string;
  project_type: string;
  framework: string;
  prompt: string;
  files: FileItem[];
  file_count: number;
  created_at: string;
  message?: string;
}

export interface GenerateResponse {
  success: boolean;
  project: Project;
  generation_time_ms: number;
}

export interface EditResponse {
  success: boolean;
  project: Project;
  changes_summary: string;
}

// ── API Methods ───────────────────────────────────────────────────────────────

/** Generate a new project from a natural-language prompt. */
export const generateProject = async (
  prompt: string,
  projectType: string,
  provider?: string,
  stylePreferences?: Record<string, string>,
): Promise<GenerateResponse> => {
  const { data } = await api.post<GenerateResponse>('/generate', {
    prompt,
    project_type: projectType,
    provider,
    style_preferences: stylePreferences,
  });
  return data;
};

/** Apply a natural-language edit to an existing project. */
export const editProject = async (
  projectId: string,
  instruction: string,
  filePath?: string,
  provider?: string,
): Promise<EditResponse> => {
  const { data } = await api.post<EditResponse>('/edit', {
    project_id: projectId,
    instruction,
    file_path: filePath,
    provider,
  });
  return data;
};

/** Fetch project metadata by ID. */
export const getProject = async (projectId: string) => {
  const { data } = await api.get(`/project/${projectId}`);
  return data;
};

/** Start background Vite preview server for React project. */
export const startReactPreview = async (projectId: string) => {
  const { data } = await api.post(`/project/${projectId}/preview/start`);
  return data;
};

/** Get status, port, and live logs of background preview server. */
export const getReactPreviewStatus = async (projectId: string) => {
  const { data } = await api.get(`/project/${projectId}/preview/status`);
  return data;
};

/** Stop background preview server. */
export const stopReactPreview = async (projectId: string) => {
  const { data } = await api.post(`/project/${projectId}/preview/stop`);
  return data;
};

/** Get the download URL for a project ZIP. */
export const getDownloadUrl = (projectId: string) =>
  `${API_BASE_URL}/download/${projectId}`;

/** Health check. */
export const healthCheck = async () => {
  // Strip /api/v1 to reach the root health endpoint while respecting VITE_API_BASE_URL
  const healthBase = API_BASE_URL.replace(/\/api\/v\d+\/?$/, '');
  const { data } = await api.get('/health', { baseURL: healthBase });
  return data;
};

export default api;
