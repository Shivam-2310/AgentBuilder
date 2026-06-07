import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import {
  LayoutDashboard,
  MessageSquare,
  Bot,
  Key,
  BarChart3,
  LogOut,
  Zap,
  User,
  ChevronLeft,
  Menu,
} from 'lucide-react';
import { useState } from 'react';
import './DashboardLayout.css';

export default function DashboardLayout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const navItems = [
    { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/orchestrator', icon: MessageSquare, label: 'New Agent' },
    { to: '/providers', icon: Key, label: 'Providers' },
    { to: '/analytics', icon: BarChart3, label: 'Analytics' },
    { to: '/profile', icon: User, label: 'Profile' },
  ];

  return (
    <div className={`dashboard-layout ${collapsed ? 'dashboard-layout--collapsed' : ''}`}>
      <aside className="sidebar">
        <div className="sidebar__header">
          <NavLink to="/dashboard" className="sidebar__logo">
            <div className="sidebar__logo-icon">
              <Zap size={20} />
            </div>
            {!collapsed && <span className="sidebar__logo-text">AgentBuilder</span>}
          </NavLink>
          <button
            className="sidebar__collapse-btn"
            onClick={() => setCollapsed(!collapsed)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <ChevronLeft size={16} className={collapsed ? 'sidebar__collapse-icon--flip' : ''} />
          </button>
        </div>

        <nav className="sidebar__nav">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/dashboard'}
              className={({ isActive }) =>
                `sidebar__link ${isActive ? 'sidebar__link--active' : ''}`
              }
              title={label}
            >
              <Icon size={20} />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar__footer">
          <div className="sidebar__user">
            <div className="sidebar__avatar">
              {user?.full_name?.[0] || user?.username?.[0] || '?'}
            </div>
            {!collapsed && (
              <div className="sidebar__user-info">
                <span className="sidebar__user-name">{user?.full_name || user?.username}</span>
                <span className="sidebar__user-email">{user?.email}</span>
              </div>
            )}
          </div>
          <button onClick={handleLogout} className="sidebar__logout" title="Logout">
            <LogOut size={18} />
            {!collapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <div className="dashboard-main__content">
          {children}
        </div>
      </main>
    </div>
  );
}
