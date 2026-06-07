import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import agentService from '../../services/agents';
import { Bot, Plus, ArrowRight, Sparkles, Clock, Search, Filter, MoreVertical, Globe, BarChart3, Settings, Trash2, Copy, Power, PowerOff } from 'lucide-react';
import './Dashboard.css';

export default function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [stats, setStats] = useState({ total: 0, active: 0, draft: 0 });

  useEffect(() => {
    loadAgents();
  }, [search, statusFilter, typeFilter]);

  const loadAgents = async () => {
    try {
      const res = await agentService.list({
        search: search || undefined,
        status: statusFilter || undefined,
        type: typeFilter || undefined,
        limit: 50,
      });
      setAgents(res?.data ?? []);
      const a = res?.data ?? [];
      setStats({
        total: res.total || a.length,
        active: a.filter((ag) => ag.status === 'active').length,
        draft: a.filter((ag) => ag.status === 'draft').length,
      });
    } catch (err) {
      console.error('Failed to load agents:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this agent? This cannot be undone.')) return;
    try {
      await agentService.delete(id);
      loadAgents();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleToggle = async (agent) => {
    try {
      if (agent.status === 'active') {
        await agentService.disable(agent.id);
      } else if (agent.status === 'disabled') {
        await agentService.enable(agent.id);
      }
      loadAgents();
    } catch (err) {
      alert(err.message);
    }
  };

  const getStatusBadge = (status) => {
    const map = {
      active: { className: 'badge--success', label: 'Active' },
      draft: { className: 'badge--neutral', label: 'Draft' },
      building: { className: 'badge--warning', label: 'Building' },
      failed: { className: 'badge--danger', label: 'Failed' },
      disabled: { className: 'badge--neutral', label: 'Disabled' },
    };
    const s = map[status] || map.draft;
    return <span className={`badge ${s.className}`}>{s.label}</span>;
  };

  return (
    <div className="dashboard">
      {/* Header */}
      <div className="dashboard__header">
        <div>
          <h1 className="dashboard__title">
            Welcome back, <span className="dashboard__name">{user?.full_name || user?.username}</span>
          </h1>
          <p className="dashboard__subtitle">Manage your AI agents and create new ones.</p>
        </div>
        <Link to="/orchestrator" className="btn btn-primary" id="dashboard-new-agent">
          <Plus size={18} />
          New Agent
        </Link>
      </div>

      {/* Stats */}
      <div className="dashboard__stats">
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--purple"><Bot size={22} /></div>
          <div className="stat-card__info">
            <span className="stat-card__number">{stats.total}</span>
            <span className="stat-card__label">Total Agents</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--teal"><Sparkles size={22} /></div>
          <div className="stat-card__info">
            <span className="stat-card__number">{stats.active}</span>
            <span className="stat-card__label">Active</span>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__icon stat-card__icon--orange"><Clock size={22} /></div>
          <div className="stat-card__info">
            <span className="stat-card__number">{stats.draft}</span>
            <span className="stat-card__label">Drafts</span>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="dashboard__filters">
        <div className="search-input-wrapper">
          <Search size={16} className="search-input-icon" />
          <input
            type="text"
            className="form-input search-input"
            placeholder="Search agents..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select className="form-input filter-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="active">Active</option>
          <option value="draft">Draft</option>
          <option value="building">Building</option>
          <option value="failed">Failed</option>
          <option value="disabled">Disabled</option>
        </select>
        <select className="form-input filter-select" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All Types</option>
          <option value="rag">RAG Chatbot</option>
          <option value="nl2sql">NL2SQL Agent</option>
        </select>
      </div>

      {/* Agent Grid */}
      {loading ? (
        <div className="loading-state"><div className="spinner" /><p>Loading agents...</p></div>
      ) : agents.length === 0 ? (
        <div className="empty-state">
          <Bot size={48} />
          <h2>No agents yet</h2>
          <p>Create your first AI agent by chatting with our builder.</p>
          <Link to="/orchestrator" className="btn btn-primary btn-lg">
            <Plus size={18} /> Create Your First Agent
            <ArrowRight size={18} />
          </Link>
        </div>
      ) : (
        <div className="agent-grid">
          {agents.map((agent) => (
            <div key={agent.id} className="agent-card" onClick={() => navigate(`/agents/${agent.id}`)}>
              <div className="agent-card__header">
                <div className="agent-card__icon">
                  <Bot size={20} />
                </div>
                <div className="agent-card__info">
                  <h3 className="agent-card__name">{agent.name}</h3>
                  <span className="agent-card__type">{agent.agent_type === 'rag' ? 'RAG Chatbot' : agent.agent_type === 'nl2sql' ? 'NL2SQL Agent' : agent.agent_type}</span>
                </div>
                {getStatusBadge(agent.status)}
              </div>
              {agent.description && (
                <p className="agent-card__desc">{agent.description}</p>
              )}
              <div className="agent-card__meta">
                <span>{agent.provider} / {agent.model}</span>
                <span>{new Date(agent.created_at).toLocaleDateString()}</span>
              </div>
              {agent.public_url && agent.status === 'active' && (
                <a
                  href={`/chat/${agent.slug}`}
                  className="agent-card__url"
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={(e) => e.stopPropagation()}
                >
                  <Globe size={14} />
                  /chat/{agent.slug}
                </a>
              )}
              <div className="agent-card__actions" onClick={(e) => e.stopPropagation()}>
                <button
                  className="btn-icon"
                  title={agent.status === 'active' ? 'Disable' : agent.status === 'disabled' ? 'Enable' : ''}
                  onClick={() => handleToggle(agent)}
                >
                  {agent.status === 'active' ? <PowerOff size={16} /> : <Power size={16} />}
                </button>
                <button className="btn-icon" title="Delete" onClick={() => handleDelete(agent.id)}>
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
