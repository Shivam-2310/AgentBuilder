import { Link } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { Bot, Plus, ArrowRight, Sparkles, Clock } from 'lucide-react';
import './Dashboard.css';

export default function Dashboard() {
  const { user } = useAuth();

  return (
    <div className="dashboard">
      <div className="container">
        {/* Welcome Header */}
        <div className="dashboard__header animate-fade-in-up">
          <div>
            <h1 className="dashboard__title">
              Welcome back, <span className="dashboard__name">{user?.full_name || user?.username}</span>
            </h1>
            <p className="dashboard__subtitle">Here's an overview of your agents and activity.</p>
          </div>
          <button className="btn btn-primary" id="dashboard-new-agent" disabled>
            <Plus size={18} />
            New Agent
          </button>
        </div>

        {/* Stats Cards */}
        <div className="dashboard__stats animate-fade-in-up delay-1">
          <div className="stat-card glass">
            <div className="stat-card__icon stat-card__icon--purple">
              <Bot size={22} />
            </div>
            <div className="stat-card__info">
              <span className="stat-card__number">0</span>
              <span className="stat-card__label">Agents Created</span>
            </div>
          </div>

          <div className="stat-card glass">
            <div className="stat-card__icon stat-card__icon--teal">
              <Sparkles size={22} />
            </div>
            <div className="stat-card__info">
              <span className="stat-card__number">0</span>
              <span className="stat-card__label">Active Deployments</span>
            </div>
          </div>

          <div className="stat-card glass">
            <div className="stat-card__icon stat-card__icon--orange">
              <Clock size={22} />
            </div>
            <div className="stat-card__info">
              <span className="stat-card__number">—</span>
              <span className="stat-card__label">Last Activity</span>
            </div>
          </div>
        </div>

        {/* Empty State */}
        <div className="dashboard__empty glass animate-fade-in-up delay-2">
          <div className="dashboard__empty-icon">
            <Bot size={48} />
          </div>
          <h2 className="dashboard__empty-title">No agents yet</h2>
          <p className="dashboard__empty-desc">
            Create your first intelligent agent by chatting with our builder bot.
            It'll guide you through the entire process.
          </p>
          <button className="btn btn-primary btn-lg" disabled>
            <Plus size={18} />
            Create Your First Agent
            <ArrowRight size={18} />
          </button>
          <p className="dashboard__empty-hint">
            Agent creation coming soon! For now, complete your profile.
          </p>
        </div>
      </div>
    </div>
  );
}
