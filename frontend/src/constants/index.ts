// Application-wide constants

export const APP_NAME = 'Prompt2Web AI Studio';
export const APP_VERSION = '1.0.0';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// ── Project Types ────────────────────────────────────────────────────────────
export const PROJECT_TYPES = [
  { value: 'html',       label: 'HTML / CSS / JS',   icon: '🌐', description: 'Static website with vanilla JS' },
  { value: 'react',      label: 'React + Vite',       icon: '⚛️',  description: 'Modern React TypeScript app' },
  { value: 'landing',    label: 'Landing Page',        icon: '🚀', description: 'Marketing & conversion page' },
  { value: 'dashboard',  label: 'Dashboard',           icon: '📊', description: 'Admin panel / analytics' },
  { value: 'portfolio',  label: 'Portfolio',           icon: '🎨', description: 'Personal portfolio website' },
  { value: 'multi_page', label: 'Multi-Page',          icon: '📄', description: 'Multi-page website' },
] as const;

export type ProjectTypeValue = (typeof PROJECT_TYPES)[number]['value'];

// ── Nav Links ────────────────────────────────────────────────────────────────
export const NAV_LINKS = [
  { path: '/',          label: 'Home' },
  { path: '/workspace', label: 'Workspace' },
  { path: '/projects',  label: 'Projects' },
  { path: '/templates', label: 'Templates' },
  { path: '/settings',  label: 'Settings' },
  { path: '/about',     label: 'About' },
] as const;

// ── AI Providers ─────────────────────────────────────────────────────────────
export const AI_PROVIDERS = [
  { value: 'mock',    label: 'Mock (Dev)',   status: 'available' },
  { value: 'gemini',  label: 'Google Gemini', status: 'coming_soon' },
  { value: 'openai',  label: 'OpenAI GPT-4', status: 'coming_soon' },
  { value: 'claude',  label: 'Anthropic Claude', status: 'coming_soon' },
] as const;

// ── Preview Devices ──────────────────────────────────────────────────────────
export const PREVIEW_DEVICES = [
  { value: 'desktop', label: 'Desktop', width: '100%',  icon: '🖥️'  },
  { value: 'tablet',  label: 'Tablet',  width: '768px', icon: '📱'  },
  { value: 'mobile',  label: 'Mobile',  width: '375px', icon: '📲'  },
] as const;

// ── Template Gallery ─────────────────────────────────────────────────────────
export const TEMPLATES = [
  {
    id: 'saas-landing',
    name: 'SaaS Landing',
    type: 'landing',
    description: 'Modern SaaS product landing page with pricing',
    tags: ['business', 'marketing'],
    prompt: 'Build a modern SaaS landing page with hero section, features grid, pricing tiers, testimonials, and FAQ.',
  },
  {
    id: 'portfolio-dark',
    name: 'Portfolio Dark',
    type: 'portfolio',
    description: 'Sleek dark portfolio for developers',
    tags: ['personal', 'creative'],
    prompt: 'Create a dark-themed developer portfolio with hero, about, skills, projects grid, and contact form.',
  },
  {
    id: 'analytics-dashboard',
    name: 'Analytics Dashboard',
    type: 'dashboard',
    description: 'Data analytics dashboard with KPI cards',
    tags: ['admin', 'data'],
    prompt: 'Build a React analytics dashboard with sidebar nav, KPI stat cards, charts area, and data table.',
  },
  {
    id: 'agency-site',
    name: 'Creative Agency',
    type: 'html',
    description: 'Bold creative agency website',
    tags: ['business', 'creative'],
    prompt: 'Create a bold creative agency website with full-screen hero, services, portfolio grid, team, and contact.',
  },
  {
    id: 'blog-landing',
    name: 'Blog / Magazine',
    type: 'multi_page',
    description: 'Clean blog with article cards',
    tags: ['content', 'personal'],
    prompt: 'Build a clean blog website with header, featured article, articles grid, categories sidebar, and footer.',
  },
  {
    id: 'startup-pitch',
    name: 'Startup Pitch',
    type: 'landing',
    description: 'Startup pitch / product launch page',
    tags: ['startup', 'marketing'],
    prompt: 'Create a startup pitch page with animated hero, problem/solution section, how it works, team, and waitlist signup.',
  },
] as const;

// ── Local Storage Keys ───────────────────────────────────────────────────────
export const STORAGE_KEYS = {
  RECENT_PROJECTS: 'p2w_recent_projects',
  SETTINGS:        'p2w_settings',
  THEME:           'p2w_theme',
} as const;

// ── Limits ───────────────────────────────────────────────────────────────────
export const MAX_PROMPT_LENGTH = 4000;
export const MAX_RECENT_PROJECTS = 10;
