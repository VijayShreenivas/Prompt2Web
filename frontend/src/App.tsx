import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  MessageSquare,
  History,
  Layout,
  Sparkles,
  ChevronLeft,
  ChevronRight,
  Monitor,
  Tablet as TabletIcon,
  Phone,
  Download,
  AlertCircle,
  Send,
  Code2,
  Eye,
  Sun,
  Moon,
  Wifi,
  WifiOff,
} from 'lucide-react';
import Editor from '@monaco-editor/react';

import { useAppStore }       from './store/useAppStore';
import { PROJECT_TYPES, TEMPLATES, PREVIEW_DEVICES } from './constants';
import { getDownloadUrl, healthCheck, startReactPreview, getReactPreviewStatus, stopReactPreview } from './services/api';
import { formatDuration, getFileIcon }  from './utils/formatters';
import AnimatedButton    from './components/ui/AnimatedButton';
import NotificationToast from './components/ui/NotificationToast';
import AuroraBackground  from './components/effects/AuroraBackground';
import ParticleBackground from './components/effects/ParticleBackground';
import CursorGlow        from './components/effects/CursorGlow';
import { useGenerate }   from './hooks/useGenerate';
import { useTheme }      from './hooks/useTheme';

export default function App() {
  // ── Store ──────────────────────────────────────────────────────────────────
  const {
    sidebarOpen,        setSidebarOpen,
    previewDevice,      setPreviewDevice,
    isLoading,          loadingMessage,
    currentPrompt,      setCurrentPrompt,
    selectedProjectType, setSelectedProjectType,
    currentProject,     setCurrentProject,
    selectedFile,       setSelectedFile,
    generationTimeMs,
    chatMessages,       addChatMessage,
    recentProjects,
    aiProvider,         setAiProvider,
    updateFileContent,
  } = useAppStore();

  // ── Hooks (existing, now wired) ───────────────────────────────────────────
  const { generate, edit } = useGenerate();
  const { theme, toggleTheme } = useTheme(); // also applies dark/light class to <html>

  // ── Derived values ─────────────────────────────────────────────────────────
  const editorTheme   = theme === 'dark' ? 'vs-dark' : 'light';
  const isReactProject = currentProject
    ? ['react', 'dashboard'].includes(currentProject.project_type)
    : false;
  const activeFileObject = currentProject?.files.find((f) => f.path === selectedFile);

  // ── Local UI state ─────────────────────────────────────────────────────────
  const [sidebarTab,    setSidebarTab]    = useState<'chat' | 'history' | 'templates'>('chat');
  const [chatInput,     setChatInput]     = useState('');
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  const chatEndRef = useRef<HTMLDivElement>(null);

  // ── Backend health polling ─────────────────────────────────────────────────
  useEffect(() => {
    const check = async () => {
      try   { await healthCheck(); setBackendOnline(true);  }
      catch { setBackendOnline(false); }
    };
    check();
    const id = setInterval(check, 10_000);
    return () => clearInterval(id);
  }, []);

  // ── Auto-scroll chat ───────────────────────────────────────────────────────
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatMessages]);

  // ── Handlers ───────────────────────────────────────────────────────────────
  const handleGenerate = async () => {
    if (!currentPrompt.trim() || isLoading) return;
    try { await generate(currentPrompt, selectedProjectType); }
    catch { /* handled inside useGenerate */ }
  };

  const handleSendChat = async () => {
    if (!chatInput.trim() || isLoading) return;
    const instruction = chatInput;
    setChatInput('');

    if (!currentProject) {
      addChatMessage({ role: 'system', content: 'Please generate a project first before sending edit instructions.' });
      return;
    }

    try { await edit(currentProject.id, instruction, selectedFile || undefined); }
    catch { /* handled inside useGenerate */ }
  };

  const handleSelectTemplate = (prompt: string, type: string) => {
    setCurrentPrompt(prompt);
    setSelectedProjectType(type);
    setSidebarTab('chat');
  };

  // ── Preview builder (HTML/CSS/JS only) ─────────────────────────────────────
  const getSandboxSrcDoc = (): string => {
    if (!currentProject || isReactProject) return '';

    const indexFile = currentProject.files.find((f) => f.path === 'index.html');
    if (!indexFile) {
      const first = currentProject.files[0];
      return first
        ? `<pre style="padding:1rem;font-family:monospace;background:#1e1e2e;color:#cdd6f4;white-space:pre-wrap;">${first.content.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}</pre>`
        : '';
    }

    let html = indexFile.content;

    const cssFile = currentProject.files.find((f) => f.path === 'styles.css');
    if (cssFile) {
      const tag = `<style>\n${cssFile.content}\n</style>`;
      html = html.includes('</head>')
        ? html.replace('</head>', `${tag}\n</head>`)
        : tag + html;
    }

    const jsFile = currentProject.files.find((f) => f.path === 'app.js');
    if (jsFile) {
      const tag = `<script>\n${jsFile.content}\n</script>`;
      html = html.includes('</body>')
        ? html.replace('</body>', `${tag}\n</body>`)
        : html + tag;
    }

    return html;
  };

  // ── Preview states & real React server coordinator ──────────────────────────────────
  const [reactBuildState, setReactBuildState] = useState<'idle' | 'installing' | 'compiling' | 'running' | 'error'>('idle');
  const [reactBuildProgress, setReactBuildProgress] = useState(0);
  const [reactBuildLog, setReactBuildLog] = useState<string[]>([]);
  const [reactPreviewPort, setReactPreviewPort] = useState<number | null>(null);
  const [previewKey, setPreviewKey] = useState(0); // For reloading the iframe

  // Auto-trigger preview start/polling on React project load / changes
  useEffect(() => {
    if (!currentProject) {
      setReactBuildState('idle');
      return;
    }

    if (isReactProject) {
      setReactBuildState('installing');
      setReactBuildProgress(15);
      setReactBuildLog(['[system] Initializing React/Vite dev server...']);
      setReactPreviewPort(null);

      // Start the preview server on backend
      startReactPreview(currentProject.id)
        .then((data) => {
          setReactBuildLog(data.logs || []);
        })
        .catch((err) => {
          setReactBuildState('error');
          setReactBuildLog(prev => [...prev, `[system] Failed to start preview server: ${err.message}`]);
        });

      // Poll status every 1.5 seconds
      let isSubscribed = true;
      const intervalId = setInterval(() => {
        getReactPreviewStatus(currentProject.id)
          .then((data) => {
            if (!isSubscribed) return;
            setReactBuildState(data.status);
            setReactBuildLog(data.logs || []);
            if (data.port) {
              setReactPreviewPort(data.port);
            }
            // Update progress bar based on states
            if (data.status === 'installing') {
              setReactBuildProgress(30);
            } else if (data.status === 'compiling') {
              setReactBuildProgress(60);
            } else if (data.status === 'running') {
              setReactBuildProgress(100);
            } else if (data.status === 'error') {
              setReactBuildProgress(0);
            }
          })
          .catch((err) => {
            if (!isSubscribed) return;
            setReactBuildState('error');
            setReactBuildLog(prev => [...prev, `[system] Error fetching status: ${err.message}`]);
          });
      }, 1500);

      return () => {
        isSubscribed = false;
        clearInterval(intervalId);
      };
    } else {
      setReactBuildState('idle');
    }
  }, [currentProject?.id, isReactProject]);

  const handleReloadPreview = () => {
    setPreviewKey(prev => prev + 1);
    if (isReactProject && currentProject) {
      setReactBuildState('installing');
      setReactBuildProgress(15);
      setReactBuildLog(['[system] Reloading Vite compilation server...']);
      startReactPreview(currentProject.id)
        .catch((err) => {
          setReactBuildState('error');
          setReactBuildLog(prev => [...prev, `[system] Failed to restart: ${err.message}`]);
        });
    }
  };

  const handleOpenInBrowser = () => {
    if (!currentProject) return;
    if (isReactProject) {
      if (reactPreviewPort) {
        window.open(`http://localhost:${reactPreviewPort}/`, '_blank');
      } else {
        alert("Server is not running yet.");
      }
    } else {
      // For static projects, we can open a blob URL of the compiled index.html
      const doc = getSandboxSrcDoc();
      const blob = new Blob([doc], { type: 'text/html' });
      const url = URL.createObjectURL(blob);
      window.open(url, '_blank');
    }
  };

  // ── Render ─────────────────────────────────────────────────────────────────
  return (
    <div className="relative min-h-screen flex flex-col bg-dark-400 text-slate-100 overflow-hidden">

      {/* ── Visual effects (z-0) ─────────────────────────────────────────── */}
      <AuroraBackground />
      <ParticleBackground />
      <CursorGlow />

      {/* ── Notification toasts ──────────────────────────────────────────── */}
      <NotificationToast />

      {/* ── Top header (z-10) ────────────────────────────────────────────── */}
      <header className="z-10 flex h-14 items-center justify-between border-b border-brand-900/30 glass px-4 flex-shrink-0">
        <div className="flex items-center gap-3">
          <button
            id="sidebar-toggle"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-white/5 transition"
            title="Toggle Sidebar"
          >
            {sidebarOpen
              ? <ChevronLeft  className="w-5 h-5" />
              : <ChevronRight className="w-5 h-5" />}
          </button>

          <div className="flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-brand-400 animate-pulse" />
            <span className="font-bold tracking-tight text-lg bg-gradient-to-r from-brand-400 to-purple-400 bg-clip-text text-transparent">
              Prompt2Web AI Studio
            </span>
            <span className="text-xs px-2 py-0.5 rounded-full bg-brand-500/10 border border-brand-500/20 text-brand-300">
              v1.0
            </span>
          </div>
        </div>

        <div className="flex items-center gap-4">
          {/* Server status */}
          <div className="flex items-center gap-1.5 text-xs">
            {backendOnline === true  && <><Wifi    className="w-4 h-4 text-green-500" /><span className="text-green-500 font-medium">Online</span></>}
            {backendOnline === false && <><WifiOff className="w-4 h-4 text-red-500"   /><span className="text-red-500   font-medium">Offline</span></>}
            {backendOnline === null  && <><div className="w-2.5 h-2.5 rounded-full bg-slate-500 animate-pulse" /><span className="text-slate-400">Checking…</span></>}
          </div>

          {/* AI provider selector */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400">Model:</span>
            <select
              id="ai-provider-select"
              value={aiProvider}
              onChange={(e) => setAiProvider(e.target.value)}
              className="bg-dark-300 border border-brand-900/30 text-xs rounded-lg px-2 py-1 focus:ring-1 focus:ring-brand-500 focus:outline-none"
            >
              <option value="mock">Mock Engine (Fast)</option>
              <option value="gemini">Gemini Pro</option>
              <option value="openai"  disabled>OpenAI GPT-4 (Soon)</option>
              <option value="claude"  disabled>Claude 3.5 Sonnet (Soon)</option>
            </select>
          </div>

          {/* Theme toggle */}
          <button
            id="theme-toggle"
            onClick={toggleTheme}
            className="p-2 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-white/5 transition"
            title="Toggle Theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* ── Main workspace ───────────────────────────────────────────────── */}
      <div className="flex-1 flex overflow-hidden z-10 min-h-0">

        {/* Left sidebar */}
        <AnimatePresence initial={false}>
          {sidebarOpen && (
            <motion.aside
              key="sidebar"
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 340, opacity: 1 }}
              exit={{    width: 0, opacity: 0 }}
              transition={{ duration: 0.2, ease: 'easeInOut' }}
              className="flex flex-col border-r border-brand-900/30 bg-dark-300/80 backdrop-blur-md overflow-hidden flex-shrink-0"
            >
              {/* Tab bar */}
              <div className="flex border-b border-brand-900/20 px-2 py-1.5 gap-1 flex-shrink-0">
                {(['chat', 'history', 'templates'] as const).map((tab) => (
                  <button
                    key={tab}
                    id={`sidebar-tab-${tab}`}
                    onClick={() => setSidebarTab(tab)}
                    className={`flex-1 flex items-center justify-center gap-1.5 py-2 px-1 text-xs font-semibold rounded-lg transition-all ${
                      sidebarTab === tab
                        ? 'bg-brand-500/15 border border-brand-500/20 text-brand-300'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                    }`}
                  >
                    {tab === 'chat'      && <MessageSquare className="w-3.5 h-3.5" />}
                    {tab === 'history'   && <History       className="w-3.5 h-3.5" />}
                    {tab === 'templates' && <Layout        className="w-3.5 h-3.5" />}
                    <span className="capitalize">{tab}</span>
                  </button>
                ))}
              </div>

              {/* Tab content */}
              <div className="flex-1 overflow-y-auto p-4 min-h-0">

                {/* ── Chat tab ── */}
                {sidebarTab === 'chat' && (
                  <div className="h-full flex flex-col">
                    <div className="flex-1 overflow-y-auto space-y-3 mb-3 pr-1">
                      {chatMessages.length === 0 ? (
                        <div className="h-full flex flex-col items-center justify-center text-center py-8">
                          <MessageSquare className="w-8 h-8 text-brand-500/40 mb-2" />
                          <p className="text-xs text-slate-400 max-w-[200px]">
                            Generate a project above, then send edit instructions here.
                          </p>
                        </div>
                      ) : (
                        chatMessages.map((msg) => (
                          <div
                            key={msg.id}
                            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                          >
                            <span className="text-[10px] text-slate-500 mb-1 px-1">
                              {msg.role === 'user' ? 'You' : msg.role === 'assistant' ? 'AI Assistant' : 'System'}
                            </span>
                            <div className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                              msg.role === 'user'
                                ? 'bg-brand-600 text-white rounded-tr-none'
                                : msg.role === 'system'
                                ? 'bg-red-500/10 border border-red-500/20 text-red-300'
                                : 'bg-dark-200/90 border border-white/5 text-slate-200 rounded-tl-none'
                            }`}>
                              {msg.content}
                            </div>
                          </div>
                        ))
                      )}
                      <div ref={chatEndRef} />
                    </div>

                    {/* Chat input */}
                    <div className="flex items-center gap-1.5 border border-white/10 rounded-xl bg-dark-200/50 p-1">
                      <input
                        id="chat-input"
                        type="text"
                        placeholder="Request a design edit or feature modification…"
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleSendChat()}
                        disabled={isLoading}
                        className="flex-1 bg-transparent border-0 text-xs px-2.5 py-1.5 focus:ring-0 focus:outline-none disabled:opacity-40"
                      />
                      <button
                        id="chat-send-btn"
                        onClick={handleSendChat}
                        disabled={isLoading || !chatInput.trim()}
                        className="p-1.5 bg-brand-500 rounded-lg hover:bg-brand-600 text-white transition disabled:opacity-40 disabled:cursor-not-allowed"
                        title="Send"
                      >
                        <Send className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                )}

                {/* ── History tab ── */}
                {sidebarTab === 'history' && (
                  <div className="space-y-2">
                    {recentProjects.length === 0 ? (
                      <div className="text-center py-8 text-xs text-slate-500">No previous projects.</div>
                    ) : (
                      recentProjects.map((p) => (
                        <div
                          key={p.id}
                          id={`history-item-${p.id}`}
                          onClick={() => setCurrentProject(p)}
                          className={`group flex items-center justify-between p-3 rounded-xl cursor-pointer border transition-all ${
                            currentProject?.id === p.id
                              ? 'bg-brand-500/10 border-brand-500/30'
                              : 'bg-dark-200/50 border-white/5 hover:border-brand-500/20'
                          }`}
                        >
                          <div className="flex flex-col gap-0.5 overflow-hidden">
                            <span className="text-xs font-semibold text-slate-200 truncate group-hover:text-brand-300">
                              {p.prompt}
                            </span>
                            <span className="text-[10px] text-slate-400 capitalize">
                              {p.project_type} • {p.file_count} files
                            </span>
                          </div>
                          <span className="text-[10px] text-slate-500 flex-shrink-0 ml-2">
                            {new Date(p.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                )}

                {/* ── Templates tab ── */}
                {sidebarTab === 'templates' && (
                  <div className="grid grid-cols-1 gap-2.5">
                    {TEMPLATES.map((tmpl) => (
                      <div
                        key={tmpl.id}
                        id={`template-${tmpl.id}`}
                        onClick={() => handleSelectTemplate(tmpl.prompt, tmpl.type)}
                        className="p-3 bg-dark-200/40 hover:bg-dark-200/80 border border-white/5 hover:border-brand-500/20 rounded-xl cursor-pointer transition"
                      >
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-sm">
                            {tmpl.type === 'landing' ? '🚀' : tmpl.type === 'dashboard' ? '📊' : '🌐'}
                          </span>
                          <span className="text-xs font-semibold text-slate-200">{tmpl.name}</span>
                        </div>
                        <p className="text-[10px] text-slate-400 line-clamp-2">{tmpl.description}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </motion.aside>
          )}
        </AnimatePresence>

        {/* ── Center: Prompt bar + Monaco editor ──────────────────────────── */}
        <main className="flex-1 flex flex-col min-w-0 bg-dark-300/30 overflow-hidden">

          {/* Prompt entry bar */}
          <div className="p-4 border-b border-brand-900/15 glass flex-shrink-0">
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="flex-1 flex items-center gap-2 border border-white/10 rounded-xl bg-dark-200/40 px-3 py-1.5 focus-within:border-brand-500/40 transition">
                <Sparkles className="w-4 h-4 text-brand-400 flex-shrink-0" />
                <input
                  id="prompt-input"
                  type="text"
                  placeholder="Describe the website or interface you want to create…"
                  value={currentPrompt}
                  onChange={(e) => setCurrentPrompt(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
                  className="w-full bg-transparent border-0 text-xs py-1 px-1 focus:ring-0 focus:outline-none"
                />
              </div>

              <div className="flex gap-2">
                <select
                  id="project-type-select"
                  value={selectedProjectType}
                  onChange={(e) => setSelectedProjectType(e.target.value)}
                  className="bg-dark-200 border border-white/10 text-xs rounded-xl px-3 py-2.5 focus:outline-none"
                >
                  {PROJECT_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>{t.icon} {t.label}</option>
                  ))}
                </select>

                <AnimatedButton
                  id="generate-btn"
                  variant="primary"
                  onClick={handleGenerate}
                  loading={isLoading}
                  disabled={!currentPrompt.trim() || isLoading}
                  icon={<Sparkles className="w-4 h-4" />}
                >
                  Generate
                </AnimatedButton>
              </div>
            </div>
          </div>

          {/* Editor area */}
          <div className="flex-1 flex flex-col overflow-hidden min-h-0">
            {currentProject ? (
              <>
                {/* File tabs + download */}
                <div className="flex items-center justify-between bg-dark-200/50 border-b border-brand-900/10 px-2 overflow-x-auto whitespace-nowrap flex-shrink-0">
                  <div className="flex gap-1 py-1">
                    {currentProject.files.map((file) => (
                      <button
                        key={file.path}
                        id={`file-tab-${file.path.replace(/[^a-z0-9]/gi, '-')}`}
                        onClick={() => setSelectedFile(file.path)}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                          selectedFile === file.path
                            ? 'bg-dark-100/90 text-brand-300 border border-brand-500/10 shadow'
                            : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'
                        }`}
                      >
                        <span className="text-[11px]">{getFileIcon(file.path)}</span>
                        <span>{file.path}</span>
                      </button>
                    ))}
                  </div>

                  <div className="flex items-center gap-2 pr-2 flex-shrink-0">
                    <a
                      id="download-zip-btn"
                      href={getDownloadUrl(currentProject.id)}
                      download
                      className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded bg-brand-500/10 hover:bg-brand-500/20 text-brand-300 border border-brand-500/25 transition"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download ZIP</span>
                    </a>
                  </div>
                </div>

                {/* Monaco editor (editable) */}
                <div className="flex-1 relative min-h-0">
                  <Editor
                    height="100%"
                    theme={editorTheme}
                    language={activeFileObject?.language || 'html'}
                    value={activeFileObject?.content || ''}
                    onChange={(value) => {
                      if (selectedFile && value !== undefined) {
                        updateFileContent(selectedFile, value);
                      }
                    }}
                    options={{
                      readOnly:              false,
                      minimap:               { enabled: false },
                      fontSize:              13,
                      lineNumbers:           'on',
                      scrollBeyondLastLine:  false,
                      automaticLayout:       true,
                      fontFamily:            "'JetBrains Mono', 'Fira Code', monospace",
                      tabSize:               2,
                      wordWrap:              'on',
                      padding:               { top: 12 },
                      renderLineHighlight:   'line',
                    }}
                  />
                </div>
              </>
            ) : (
              /* Empty state */
              <div className="flex-1 flex flex-col items-center justify-center text-center p-8">
                <div className="p-4 bg-brand-500/5 rounded-full border border-brand-500/10 mb-4 animate-float">
                  <Code2 className="w-10 h-10 text-brand-400" />
                </div>
                <h3 className="text-base font-bold text-slate-200 mb-2">No Active Workspace</h3>
                <p className="text-xs text-slate-400 max-w-sm leading-relaxed">
                  Write a prompt above and click <strong className="text-brand-300">Generate</strong>, or pick a preset from the <strong className="text-brand-300">Templates</strong> tab.
                </p>
              </div>
            )}
          </div>
        </main>

        {/* ── Right: Preview panel ─────────────────────────────────────────── */}
        <section className="w-[450px] lg:w-[500px] border-l border-brand-900/30 flex flex-col overflow-hidden bg-dark-300/40 flex-shrink-0">

          {/* Preview controls bar */}
          <div className="h-12 border-b border-brand-900/15 glass flex items-center justify-between px-4 flex-shrink-0">
            <div className="flex items-center gap-2">
              <Eye className="w-4 h-4 text-brand-400" />
              <span className="text-xs font-semibold text-slate-200">Interactive Preview</span>
              {isReactProject && (
                <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-yellow-500/10 border border-yellow-500/20 text-yellow-300">
                  Vite Stack
                </span>
              )}
            </div>

            {/* Reload & Open Browser Control Actions */}
            {currentProject && (
              <div className="flex items-center gap-2">
                <button
                  id="preview-reload-btn"
                  onClick={handleReloadPreview}
                  className="p-1 rounded text-slate-400 hover:text-slate-200 hover:bg-white/5 transition text-xs"
                  title="Reload Preview"
                >
                  🔄 Reload
                </button>
                <button
                  id="preview-open-browser-btn"
                  onClick={handleOpenInBrowser}
                  className="p-1 rounded text-slate-400 hover:text-slate-200 hover:bg-white/5 transition text-xs"
                  title="Open in new window"
                >
                  ↗️ Open External
                </button>
              </div>
            )}

            {/* Device selectors */}
            <div className="flex items-center gap-1">
              {PREVIEW_DEVICES.map((device) => (
                <button
                  key={device.value}
                  id={`preview-${device.value}`}
                  onClick={() => setPreviewDevice(device.value)}
                  title={device.label}
                  className={`p-1.5 rounded transition ${
                    previewDevice === device.value
                      ? 'bg-brand-500/20 text-brand-300'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {device.value === 'desktop' && <Monitor    className="w-3.5 h-3.5" />}
                  {device.value === 'tablet'  && <TabletIcon className="w-3.5 h-3.5" />}
                  {device.value === 'mobile'  && <Phone      className="w-3.5 h-3.5" />}
                </button>
              ))}
            </div>
          </div>

          {/* Sandbox / placeholder */}
          <div className="flex-1 bg-dark-500 flex items-center justify-center p-4 overflow-hidden relative">

            {currentProject ? (
              isReactProject && reactBuildState === 'running' && reactPreviewPort ? (
                /* React/TS live preview sandbox */
                <div
                  className="h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300 w-full"
                  style={{
                    width:
                      previewDevice === 'mobile'  ? '375px' :
                      previewDevice === 'tablet'  ? '768px' : '100%',
                    maxWidth: '100%',
                  }}
                >
                  <iframe
                    key={previewKey}
                    id="preview-iframe"
                    title="Prompt2Web React Sandbox"
                    src={`http://localhost:${reactPreviewPort}/`}
                    className="w-full h-full border-0 bg-white"
                    sandbox="allow-scripts allow-same-origin"
                  />
                </div>
              ) : isReactProject ? (
                /* React/TS projects preview build state workflow representation */
                <div className="w-full h-full flex flex-col justify-between p-4 bg-dark-400 rounded-xl border border-brand-900/20 overflow-y-auto">
                  <div className="flex flex-col gap-3">
                    <div className="flex items-center justify-between border-b border-brand-900/10 pb-2">
                      <span className="text-xs font-semibold text-slate-300">Compilation Status</span>
                      <span className={`text-[10px] px-2 py-0.5 rounded-full capitalize font-semibold ${
                        reactBuildState === 'installing' ? 'bg-blue-500/10 border border-blue-500/20 text-blue-300' :
                        reactBuildState === 'compiling' ? 'bg-yellow-500/10 border border-yellow-500/20 text-yellow-300' :
                        reactBuildState === 'error' ? 'bg-red-500/10 border border-red-500/20 text-red-300' :
                        'bg-slate-500/10 border border-slate-500/20 text-slate-300'
                      }`}>
                        {reactBuildState}
                      </span>
                    </div>

                    {/* Progress Bar */}
                    <div className="w-full bg-dark-500 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="bg-brand-500 h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${reactBuildProgress}%` }}
                      />
                    </div>

                    {/* Server Logs */}
                    <div className="bg-dark-500 p-3 rounded-lg border border-brand-900/10 font-mono text-[11px] text-slate-300 flex flex-col gap-1 min-h-[160px] max-h-[220px] overflow-y-auto">
                      {reactBuildLog.map((log, idx) => (
                        <div key={idx} className={
                          log.startsWith('[system]') ? 'text-brand-300' :
                          log.startsWith('[npm]') ? 'text-blue-300' :
                          log.startsWith('[vite]') ? 'text-green-300' :
                          'text-slate-300'
                        }>
                          {log}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                /* HTML/CSS/JS live sandbox */
                <div
                  className="h-full bg-white rounded-xl shadow-2xl overflow-hidden transition-all duration-300"
                  style={{
                    width:
                      previewDevice === 'mobile'  ? '375px' :
                      previewDevice === 'tablet'  ? '768px' : '100%',
                    maxWidth: '100%',
                  }}
                >
                  <iframe
                    key={previewKey}
                    id="preview-iframe"
                    title="Prompt2Web Sandbox"
                    srcDoc={getSandboxSrcDoc()}
                    className="w-full h-full border-0 bg-white"
                    sandbox="allow-scripts"
                  />
                </div>
              )
            ) : (
              /* No project yet */
              <div className="text-center p-4">
                <div className="w-12 h-12 border-2 border-brand-500/20 border-dashed rounded-full flex items-center justify-center mx-auto mb-3 animate-spin-slow">
                  <Eye className="w-5 h-5 text-brand-400/50" />
                </div>
                <p className="text-xs text-slate-500">Live preview renders here after generation.</p>
              </div>
            )}

            {/* Loading overlay */}
            {isLoading && (
              <div className="absolute inset-0 bg-dark-500/80 backdrop-blur-xs flex flex-col items-center justify-center z-20 gap-3">
                <div className="w-10 h-10 border-4 border-brand-500 border-t-transparent rounded-full animate-spin" />
                <p className="text-xs font-semibold text-brand-300 animate-pulse text-center px-6">
                  {loadingMessage || 'Processing…'}
                </p>
              </div>
            )}
          </div>
        </section>
      </div>

      {/* ── Status bar ───────────────────────────────────────────────────── */}
      <footer className="h-8 border-t border-brand-900/20 glass flex items-center justify-between px-4 text-[10px] text-slate-400 z-10 flex-shrink-0">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="status-bar-dot" />
            <span>Workspace Ready</span>
          </div>
          {currentProject && (
            <>
              <span className="text-slate-600">|</span>
              <span>ID: <span className="text-slate-300 font-mono">{currentProject.id.slice(0, 8)}</span></span>
              <span className="text-slate-600">|</span>
              <span className="capitalize">Type: <span className="text-slate-300">{currentProject.project_type}</span></span>
              <span className="text-slate-600">|</span>
              <span>Files: <span className="text-slate-300">{currentProject.file_count}</span></span>
            </>
          )}
        </div>

        <div>
          {generationTimeMs > 0 && (
            <span>
              Last build:{' '}
              <span className="text-brand-300 font-medium">{formatDuration(generationTimeMs)}</span>
            </span>
          )}
        </div>
      </footer>
    </div>
  );
}
