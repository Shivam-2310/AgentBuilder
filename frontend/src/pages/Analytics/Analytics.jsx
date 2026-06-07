import { useState, useEffect } from 'react';
import { BarChart3, TrendingUp, Users, MessageSquare, Zap, AlertCircle } from 'lucide-react';
import agentService from '../../services/agents';
import './Analytics.css';

export default function Analytics() {
  const [agents, setAgents] = useState([]);
  const [globalStats, setGlobalStats] = useState({
    total_agents: 0,
    total_messages: 0,
    total_tokens_in: 0,
    total_tokens_out: 0,
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [agentsRes] = await Promise.all([
        agentService.list({ limit: 50 }),
      ]);

      const agentList = agentsRes.data || [];
      setAgents(agentList);

      // Calculate global stats from individual agents
      let totalMsgs = 0;
      let totalTokensIn = 0;
      let totalTokensOut = 0;

      for (const agent of agentList) {
        try {
          const statsRes = await agentService.getAgentOverview(agent.id);
          const stats = statsRes.data || statsRes;
          totalMsgs += stats.total_messages || 0;
          totalTokensIn += stats.total_tokens_in || 0;
          totalTokensOut += stats.total_tokens_out || 0;
        } catch {
          // Agent might not have analytics yet
        }
      }

      setGlobalStats({
        total_agents: agentList.length,
        total_messages: totalMsgs,
        total_tokens_in: totalTokensIn,
        total_tokens_out: totalTokensOut,
      });
    } catch (err) {
      console.error('Failed to load analytics:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatTokens = (n) => {
    if (n >= 1000000) return `${(n / 1000000).toFixed(1)}M`;
    if (n >= 1000) return `${(n / 1000).toFixed(1)}K`;
    return n.toString();
  };

  const activeAgents = agents.filter((a) => a.status === 'active').length;
  const draftAgents = agents.filter((a) => a.status === 'draft').length;

  return (
    <div className="analytics-page">
      <div className="analytics-page__header">
        <h1 className="analytics-page__title">
          <BarChart3 size={24} />
          Analytics
        </h1>
        <p className="analytics-page__subtitle">Overview of all your agents and usage</p>
      </div>

      {loading ? (
        <div className="loading-state"><div className="spinner" /></div>
      ) : (
        <>
          {/* Global Stats */}
          <div className="analytics-grid">
            <div className="analytics-card">
              <div className="analytics-card__icon analytics-card__icon--purple">
                <Zap size={20} />
              </div>
              <span className="analytics-card__number">{globalStats.total_agents}</span>
              <span className="analytics-card__label">Total Agents</span>
            </div>
            <div className="analytics-card">
              <div className="analytics-card__icon analytics-card__icon--teal">
                <MessageSquare size={20} />
              </div>
              <span className="analytics-card__number">{formatTokens(globalStats.total_messages)}</span>
              <span className="analytics-card__label">Total Messages</span>
            </div>
            <div className="analytics-card">
              <div className="analytics-card__icon analytics-card__icon--blue">
                <TrendingUp size={20} />
              </div>
              <span className="analytics-card__number">{formatTokens(globalStats.total_tokens_in + globalStats.total_tokens_out)}</span>
              <span className="analytics-card__label">Total Tokens</span>
            </div>
            <div className="analytics-card">
              <div className="analytics-card__icon analytics-card__icon--green">
                <Users size={20} />
              </div>
              <span className="analytics-card__number">{activeAgents}</span>
              <span className="analytics-card__label">Active Agents</span>
            </div>
          </div>

          {/* Agent Breakdown */}
          <div className="analytics-section">
            <h2 className="analytics-section__title">Agent Breakdown</h2>
            <div className="analytics-breakdown">
              <div className="breakdown-bar">
                <div
                  className="breakdown-bar__fill breakdown-bar__fill--active"
                  style={{ width: `${agents.length ? (activeAgents / agents.length) * 100 : 0}%` }}
                />
                <div
                  className="breakdown-bar__fill breakdown-bar__fill--draft"
                  style={{ width: `${agents.length ? (draftAgents / agents.length) * 100 : 0}%` }}
                />
              </div>
              <div className="breakdown-legend">
                <span><span className="legend-dot legend-dot--active" /> Active ({activeAgents})</span>
                <span><span className="legend-dot legend-dot--draft" /> Draft ({draftAgents})</span>
                <span><span className="legend-dot legend-dot--other" /> Other ({agents.length - activeAgents - draftAgents})</span>
              </div>
            </div>
          </div>

          {/* Per-Agent Table */}
          <div className="analytics-section">
            <h2 className="analytics-section__title">Per-Agent Summary</h2>
            {agents.length === 0 ? (
              <p className="text-muted">No agents yet. Create one to see analytics.</p>
            ) : (
              <div className="analytics-table-wrapper">
                <table className="analytics-table">
                  <thead>
                    <tr>
                      <th>Agent</th>
                      <th>Type</th>
                      <th>Status</th>
                      <th>Provider</th>
                      <th>Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    {agents.map((a) => (
                      <tr key={a.id}>
                        <td className="analytics-table__name">{a.name}</td>
                        <td>{a.agent_type === 'rag' ? 'RAG' : 'NL2SQL'}</td>
                        <td><span className={`badge badge--${a.status === 'active' ? 'success' : 'neutral'}`}>{a.status}</span></td>
                        <td>{a.provider}</td>
                        <td>{new Date(a.created_at).toLocaleDateString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
