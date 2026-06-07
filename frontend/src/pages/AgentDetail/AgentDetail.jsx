import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import agentService from '../../services/agents';
import { Bot, ArrowLeft, Settings, Palette, Database, Activity, Hammer, MessageSquare, Globe, ExternalLink, FileText, Upload, HardDrive } from 'lucide-react';
import './AgentDetail.css';

const TABS = [
  { id: 'overview', icon: Bot, label: 'Overview' },
  { id: 'knowledge', icon: Database, label: 'Knowledge' },
  { id: 'branding', icon: Palette, label: 'Branding' },
  { id: 'build', icon: Hammer, label: 'Build Logs' },
  { id: 'test', icon: MessageSquare, label: 'Test Chat' },
  { id: 'analytics', icon: Activity, label: 'Analytics' },
];

export default function AgentDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [agent, setAgent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    loadAgent();
  }, [id]);

  const [error, setError] = useState(null);

  const loadAgent = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await agentService.get(id);
      setAgent(res?.data ?? res);
    } catch (err) {
      console.error('Failed to load agent:', err);
      setError(err.message || 'Failed to load agent');
    } finally {
      setLoading(false);
    }
  };

  const handleBuild = async () => {
    try {
      await agentService.triggerBuild(id);
      setActiveTab('build');
      alert('Build started! Check the Build Logs tab for progress.');
    } catch (err) {
      alert(err.message);
    }
  };

  if (loading) return <div className="loading-state"><div className="spinner" /><p>Loading agent...</p></div>;
  if (error) return <div className="empty-state"><h2>Error</h2><p>{error}</p></div>;
  if (!agent) return <div className="empty-state"><h2>Agent not found</h2><p>The agent you are looking for does not exist or you do not have access.</p></div>;

  return (
    <div className="agent-detail">
      {/* Header */}
      <div className="agent-detail__header">
        <button className="btn btn-ghost" onClick={() => navigate('/dashboard')}>
          <ArrowLeft size={18} /> Back
        </button>
        <div className="agent-detail__info">
          <h1 className="agent-detail__name">{agent.name}</h1>
          <span className={`badge badge--${agent.status === 'active' ? 'success' : agent.status === 'failed' ? 'danger' : 'neutral'}`}>
            {agent.status}
          </span>
          <span className="agent-detail__type">{agent.agent_type === 'rag' ? 'RAG Chatbot' : 'NL2SQL Agent'}</span>
        </div>
        <div className="agent-detail__actions">
          {agent.status === 'draft' || agent.status === 'failed' ? (
            <button className="btn btn-primary" onClick={handleBuild}>
              <Hammer size={16} /> Build & Deploy
            </button>
          ) : null}
          {agent.public_url && agent.status === 'active' && (
            <a href={`/chat/${agent.slug}`} target="_blank" rel="noopener noreferrer" className="btn btn-secondary">
              <ExternalLink size={16} /> Open Agent
            </a>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="agent-detail__tabs">
        {TABS.map(({ id: tabId, icon: Icon, label }) => (
          <button
            key={tabId}
            className={`tab-btn ${activeTab === tabId ? 'tab-btn--active' : ''}`}
            onClick={() => setActiveTab(tabId)}
          >
            <Icon size={16} />
            {label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="agent-detail__content">
        {activeTab === 'overview' && <OverviewTab agent={agent} onReload={loadAgent} />}
        {activeTab === 'knowledge' && <KnowledgeTab agentId={id} agentType={agent.agent_type} />}
        {activeTab === 'branding' && <BrandingTab agentId={id} />}
        {activeTab === 'build' && <BuildTab agentId={id} />}
        {activeTab === 'test' && <TestChatTab agent={agent} />}
        {activeTab === 'analytics' && <AnalyticsTab agentId={id} />}
      </div>
    </div>
  );
}

// ── Tab Components ────────────────────────────────────────────────────────────

function OverviewTab({ agent, onReload }) {
  return (
    <div className="overview-tab">
      <div className="overview-grid">
        <div className="overview-card">
          <h3>Details</h3>
          <dl>
            <dt>Type</dt><dd>{agent.agent_type}</dd>
            <dt>Provider</dt><dd>{agent.provider}</dd>
            <dt>Model</dt><dd>{agent.model}</dd>
            <dt>Template</dt><dd>{agent.template}</dd>
            <dt>Created</dt><dd>{new Date(agent.created_at).toLocaleDateString()}</dd>
          </dl>
        </div>
        <div className="overview-card">
          <h3>Public URL</h3>
          {agent.public_url ? (
            <a href={`/chat/${agent.slug}`} target="_blank" rel="noopener noreferrer" className="public-url-link">
              <Globe size={16} />
              /chat/{agent.slug}
            </a>
          ) : (
            <p className="text-muted">Not yet deployed</p>
          )}
        </div>
      </div>
    </div>
  );
}

function KnowledgeTab({ agentId, agentType }) {
  const [docs, setDocs] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const isRag = agentType === 'rag';
  const isNl2sql = agentType === 'nl2sql';

  useEffect(() => {
    loadDocs();
  }, [agentId]);

  const loadDocs = async () => {
    try {
      const res = await agentService.listDocuments(agentId);
      setDocs(res?.data ?? []);
    } catch (err) { console.error(err); }
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await agentService.uploadDocument(agentId, file);
      loadDocs();
    } catch (err) { alert(err.message); }
    setUploading(false);
    e.target.value = '';
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await agentService.uploadDocument(agentId, file);
      loadDocs();
    } catch (err) { alert(err.message); }
    setUploading(false);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setDragOver(false);
  };

  // Separate docs by type
  const docExtensions = ['.pdf', '.docx', '.txt', '.csv'];
  const dbExtensions = ['.db', '.sqlite', '.sqlite3'];
  const documentFiles = docs.filter(d =>
    docExtensions.some(ext => d.filename.toLowerCase().endsWith(ext))
  );
  const databaseFiles = docs.filter(d =>
    dbExtensions.some(ext => d.filename.toLowerCase().endsWith(ext))
  );

  const acceptedFileTypes = isRag
    ? '.pdf,.docx,.txt,.csv'
    : '.db,.sqlite,.sqlite3';

  const uploadLabel = isRag ? 'Upload Document' : 'Upload Database';
  const uploadHint = isRag
    ? 'Upload PDF, Word, text, or CSV files for your RAG agent\'s knowledge base.'
    : 'Upload a SQLite database file (.db, .sqlite) for your NL2SQL agent to query.';

  return (
    <div className="knowledge-tab">
      <div className="kb-header">
        <div>
          <h3>{isRag ? 'Knowledge Base Documents' : 'Database File'}</h3>
          <p className="kb-hint">{uploadHint}</p>
        </div>
        <label className="btn btn-primary">
          <Upload size={16} />
          <input type="file" accept={acceptedFileTypes} onChange={handleUpload} style={{ display: 'none' }} />
          {uploading ? 'Uploading...' : uploadLabel}
        </label>
      </div>

      {/* Drag & drop zone */}
      <div
        className={`kb-dropzone ${dragOver ? 'kb-dropzone--active' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
      >
        {isRag ? (
          <FileText size={32} />
        ) : (
          <HardDrive size={32} />
        )}
        <p className="kb-dropzone__title">
          {isRag
            ? 'Drag & drop documents here'
            : 'Drag & drop your database file here'}
        </p>
        <p className="kb-dropzone__hint">
          {isRag ? 'PDF, DOCX, TXT, CSV' : '.db, .sqlite, .sqlite3'}
        </p>
      </div>

      {/* RAG: Document Table */}
      {isRag && documentFiles.length > 0 && (
        <div className="kb-section">
          <h4 className="kb-section__title">
            <FileText size={16} />
            Documents ({documentFiles.length})
          </h4>
          <table className="docs-table">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Type</th>
                <th>Size</th>
                <th>Status</th>
                <th>Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {documentFiles.map((d) => (
                <tr key={d.id}>
                  <td className="docs-table__filename">{d.filename}</td>
                  <td>{d.mime_type?.split('/').pop() || '—'}</td>
                  <td>{(d.file_size_bytes / 1024).toFixed(1)} KB</td>
                  <td>
                    <span className={`badge badge--${d.status === 'indexed' ? 'success' : 'neutral'}`}>
                      {d.status}
                    </span>
                  </td>
                  <td>{new Date(d.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* NL2SQL: Database File Card */}
      {isNl2sql && databaseFiles.length > 0 && (
        <div className="kb-section">
          <h4 className="kb-section__title">
            <HardDrive size={16} />
            Database File
          </h4>
          {databaseFiles.map((d) => (
            <div key={d.id} className="db-file-card">
              <div className="db-file-card__icon">
                <HardDrive size={24} />
              </div>
              <div className="db-file-card__info">
                <span className="db-file-card__name">{d.filename}</span>
                <span className="db-file-card__meta">
                  {(d.file_size_bytes / 1024).toFixed(1)} KB ·{' '}
                  <span className={`badge badge--${d.status === 'indexed' ? 'success' : 'neutral'}`}>
                    {d.status}
                  </span>
                </span>
              </div>
              <span className="db-file-card__date">
                {new Date(d.created_at).toLocaleDateString()}
              </span>
            </div>
          ))}
          <p className="kb-note">
            This database will be used during the build process. The build pipeline will
            validate the schema, discover tables, and configure the query interface.
          </p>
        </div>
      )}

      {/* Empty state */}
      {docs.length === 0 && (
        <div className="kb-empty">
          <p className="text-muted">
            {isRag
              ? 'No documents uploaded yet. Upload PDFs, Word docs, or text files for your RAG agent.'
              : 'No database file uploaded yet. Upload a .db or .sqlite file for your NL2SQL agent.'}
          </p>
        </div>
      )}
    </div>
  );
}

function BrandingTab({ agentId }) {
  const [branding, setBranding] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadBranding();
  }, [agentId]);

  const loadBranding = async () => {
    try {
      const res = await agentService.getBranding(agentId);
      setBranding(res?.data ?? res);
    } catch (err) { console.error(err); }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await agentService.updateBranding(agentId, branding);
      alert('Branding updated!');
    } catch (err) { alert(err.message); }
    setSaving(false);
  };

  if (!branding) return <p>Loading...</p>;

  const fields = [
    { key: 'agent_name', label: 'Agent Name' },
    { key: 'brand_name', label: 'Brand Name' },
    { key: 'primary_color', label: 'Primary Color', type: 'color' },
    { key: 'secondary_color', label: 'Secondary Color', type: 'color' },
    { key: 'background_color', label: 'Background Color', type: 'color' },
    { key: 'welcome_message', label: 'Welcome Message', textarea: true },
    { key: 'placeholder_text', label: 'Placeholder Text' },
  ];

  return (
    <div className="branding-tab">
      <div className="branding-form">
        {fields.map(({ key, label, type, textarea }) => (
          <div className="form-group" key={key}>
            <label className="form-label">{label}</label>
            {textarea ? (
              <textarea className="form-input" value={branding[key] || ''} onChange={(e) => setBranding({ ...branding, [key]: e.target.value })} rows={3} />
            ) : (
              <input className="form-input" type={type || 'text'} value={branding[key] || ''} onChange={(e) => setBranding({ ...branding, [key]: e.target.value })} />
            )}
          </div>
        ))}
        <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
          {saving ? 'Saving...' : 'Save Branding'}
        </button>
      </div>
    </div>
  );
}

function BuildTab({ agentId }) {
  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await agentService.getBuildJobs(agentId);
        setJobs(res?.data ?? []);
      } catch (err) { console.error(err); }
    };
    load();
    const interval = setInterval(load, 5000);
    return () => clearInterval(interval);
  }, [agentId]);

  const loadJobDetail = async (jobId) => {
    try {
      const res = await agentService.getBuildJob(agentId, jobId);
      setSelectedJob(res?.data ?? res);
    } catch (err) { console.error(err); }
  };

  return (
    <div className="build-tab">
      <h3>Build History</h3>
      {jobs.length === 0 ? (
        <p className="text-muted">No builds yet. Trigger a build from the Overview tab.</p>
      ) : (
        <div className="build-list">
          {jobs.map((j) => (
            <div key={j.id} className="build-item" onClick={() => loadJobDetail(j.id)}>
              <span className={`badge badge--${j.status === 'completed' ? 'success' : j.status === 'failed' ? 'danger' : 'warning'}`}>{j.status}</span>
              <span>{new Date(j.created_at).toLocaleString()}</span>
              <span>{j.step_count} steps</span>
            </div>
          ))}
        </div>
      )}

      {selectedJob && selectedJob.steps && (
        <div className="build-steps">
          <h4>Build Steps</h4>
          {selectedJob.steps.map((s) => (
            <div key={s.id} className={`build-step build-step--${s.status}`}>
              <div className="build-step__header">
                <span className={`badge badge--${s.status === 'completed' ? 'success' : s.status === 'failed' ? 'danger' : s.status === 'running' ? 'warning' : 'neutral'}`}>{s.status}</span>
                <strong>{s.display_name || s.name}</strong>
                {s.duration_ms && <span className="text-muted">({(s.duration_ms / 1000).toFixed(1)}s)</span>}
              </div>
              {s.log && <pre className="build-step__log">{s.log}</pre>}
              {s.error_message && <pre className="build-step__error">{s.error_message}</pre>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function TestChatTab({ agent }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamContent, setStreamContent] = useState('');
  const [sessionId] = useState('test_' + Math.random().toString(36).substring(7));

  const handleSend = async () => {
    if (!input.trim() || streaming) return;
    const text = input;
    setInput('');
    setMessages((p) => [...p, { role: 'user', content: text }]);
    setStreaming(true);
    setStreamContent('');

    const token = localStorage.getItem('access_token');
    const controller = new AbortController();
    let full = '';

    try {
      const apiBase = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
      const res = await fetch(`${apiBase}/public/agents/${agent.slug}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: sessionId }),
        signal: controller.signal,
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop() || '';
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const d = JSON.parse(line.slice(6));
              if (d.text) { full += d.text; setStreamContent(full); }
            } catch {}
          }
        }
      }
      setMessages((p) => [...p, { role: 'assistant', content: full }]);
    } catch (err) {
      if (err.name !== 'AbortError') setMessages((p) => [...p, { role: 'assistant', content: 'Error: ' + err.message }]);
    }
    setStreamContent('');
    setStreaming(false);
  };

  return (
    <div className="test-chat">
      <div className="test-chat__messages">
        {messages.map((m, i) => (
          <div key={i} className={`test-msg ${m.role === 'user' ? 'test-msg--user' : ''}`}>
            <div className="test-msg__bubble">{m.content}</div>
          </div>
        ))}
        {streamContent && <div className="test-msg"><div className="test-msg__bubble">{streamContent}<span className="orch-msg__cursor">|</span></div></div>}
      </div>
      <div className="test-chat__input">
        <input className="form-input" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && handleSend()} placeholder="Test your agent..." disabled={streaming} />
        <button className="btn btn-primary" onClick={handleSend} disabled={!input.trim() || streaming}>Send</button>
      </div>
    </div>
  );
}

function AnalyticsTab({ agentId }) {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        const res = await agentService.getAgentOverview(agentId);
        setStats(res?.data ?? res);
      } catch (err) { console.error(err); }
    };
    load();
  }, [agentId]);

  if (!stats) return <p>Loading analytics...</p>;

  return (
    <div className="analytics-tab">
      <div className="analytics-grid">
        <div className="analytics-card"><span className="analytics-number">{stats.total_conversations}</span><span>Conversations</span></div>
        <div className="analytics-card"><span className="analytics-number">{stats.total_messages}</span><span>Messages</span></div>
        <div className="analytics-card"><span className="analytics-number">{stats.total_tokens_in + stats.total_tokens_out}</span><span>Tokens</span></div>
        <div className="analytics-card"><span className="analytics-number">{stats.avg_response_ms ? `${stats.avg_response_ms}ms` : 'N/A'}</span><span>Avg Response</span></div>
        <div className="analytics-card"><span className="analytics-number">{stats.error_count}</span><span>Errors</span></div>
      </div>
    </div>
  );
}
