import { useState, useEffect } from 'react';
import providerService from '../../services/providers';
import { Key, Plus, Trash2, Check, X } from 'lucide-react';
import './Providers.css';

export default function Providers() {
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ provider: 'deepseek', display_name: '', api_key: '' });
  const [saving, setSaving] = useState(false);

  useEffect(() => { loadProviders(); }, []);

  const loadProviders = async () => {
    try {
      const res = await providerService.list();
      setProviders(res.data || []);
    } catch (err) { console.error(err); }
    setLoading(false);
  };

  const handleAdd = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await providerService.add(form);
      setShowForm(false);
      setForm({ provider: 'deepseek', display_name: '', api_key: '' });
      loadProviders();
    } catch (err) { alert(err.message); }
    setSaving(false);
  };

  const handleDelete = async (id) => {
    if (!confirm('Remove this provider?')) return;
    try {
      await providerService.delete(id);
      loadProviders();
    } catch (err) { alert(err.message); }
  };

  const providerLabels = {
    deepseek: 'DeepSeek',
    openai: 'OpenAI',
    anthropic: 'Anthropic',
  };

  return (
    <div className="providers-page">
      <div className="providers__header">
        <div>
          <h1 className="providers__title">LLM Providers</h1>
          <p className="providers__subtitle">Manage your API keys for AI model providers.</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
          <Plus size={16} /> Add Provider
        </button>
      </div>

      {showForm && (
        <form className="provider-form" onSubmit={handleAdd}>
          <div className="form-group">
            <label className="form-label">Provider</label>
            <select className="form-input" value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })}>
              <option value="deepseek">DeepSeek</option>
              <option value="openai">OpenAI</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Display Name</label>
            <input className="form-input" value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} placeholder="My DeepSeek Key" required />
          </div>
          <div className="form-group">
            <label className="form-label">API Key</label>
            <input className="form-input" type="password" value={form.api_key} onChange={(e) => setForm({ ...form, api_key: e.target.value })} placeholder="sk-..." required />
          </div>
          <div className="provider-form__actions">
            <button type="button" className="btn btn-ghost" onClick={() => setShowForm(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Adding...' : 'Add Provider'}</button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="loading-state"><div className="spinner" /></div>
      ) : providers.length === 0 ? (
        <div className="empty-state">
          <Key size={48} />
          <h2>No providers configured</h2>
          <p>Add an API key for an LLM provider to start building agents.</p>
          <button className="btn btn-primary" onClick={() => setShowForm(true)}>
            <Plus size={16} /> Add Your First Provider
          </button>
        </div>
      ) : (
        <div className="provider-list">
          {providers.map((p) => (
            <div key={p.id} className="provider-card">
              <div className="provider-card__icon"><Key size={24} /></div>
              <div className="provider-card__info">
                <h3>{p.display_name}</h3>
                <span className="provider-card__type">{providerLabels[p.provider] || p.provider}</span>
              </div>
              <span className={`badge ${p.is_active ? 'badge--success' : 'badge--neutral'}`}>
                {p.is_active ? 'Active' : 'Inactive'}
              </span>
              <button className="btn-icon btn-icon--danger" onClick={() => handleDelete(p.id)} title="Remove">
                <Trash2 size={16} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
