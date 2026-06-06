import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { Menu, X, Zap, LogOut, User, ChevronDown } from 'lucide-react';
import './Navbar.css';

export default function Navbar() {
  const { user, isAuthenticated, logout } = useAuth();
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  // Close mobile menu on route change
  useEffect(() => {
    setMobileOpen(false);
    setDropdownOpen(false);
  }, [location]);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <nav className={`navbar ${scrolled ? 'navbar--scrolled' : ''}`}>
      <div className="navbar__inner container">
        {/* Logo */}
        <Link to="/" className="navbar__logo" id="nav-logo">
          <div className="navbar__logo-icon">
            <Zap size={20} />
          </div>
          <span className="navbar__logo-text">AgentBuilder</span>
        </Link>

        {/* Desktop Nav */}
        <div className="navbar__links">
          <Link to="/" className={`navbar__link ${location.pathname === '/' ? 'navbar__link--active' : ''}`}>
            Home
          </Link>
          <a href="#features" className="navbar__link">Features</a>
          <a href="#how-it-works" className="navbar__link">How It Works</a>
        </div>

        {/* Auth Actions */}
        <div className="navbar__actions">
          {isAuthenticated ? (
            <div className="navbar__user-menu">
              <button
                className="navbar__user-btn"
                onClick={() => setDropdownOpen(!dropdownOpen)}
                id="nav-user-menu"
              >
                <div className="navbar__avatar">
                  {user?.full_name?.[0] || user?.username?.[0] || '?'}
                </div>
                <span className="navbar__username">{user?.username}</span>
                <ChevronDown size={14} className={`navbar__chevron ${dropdownOpen ? 'navbar__chevron--open' : ''}`} />
              </button>

              {dropdownOpen && (
                <div className="navbar__dropdown glass-strong">
                  <Link to="/dashboard" className="navbar__dropdown-item" id="nav-dashboard">
                    <User size={16} />
                    Dashboard
                  </Link>
                  <Link to="/profile" className="navbar__dropdown-item" id="nav-profile">
                    <User size={16} />
                    Profile
                  </Link>
                  <div className="navbar__dropdown-divider" />
                  <button onClick={handleLogout} className="navbar__dropdown-item navbar__dropdown-item--danger" id="nav-logout">
                    <LogOut size={16} />
                    Logout
                  </button>
                </div>
              )}
            </div>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost" id="nav-login">
                Sign In
              </Link>
              <Link to="/register" className="btn btn-primary" id="nav-register">
                Get Started
              </Link>
            </>
          )}
        </div>

        {/* Mobile Toggle */}
        <button
          className="navbar__mobile-toggle"
          onClick={() => setMobileOpen(!mobileOpen)}
          id="nav-mobile-toggle"
        >
          {mobileOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="navbar__mobile glass-strong">
          <Link to="/" className="navbar__mobile-link">Home</Link>
          <a href="#features" className="navbar__mobile-link">Features</a>
          <a href="#how-it-works" className="navbar__mobile-link">How It Works</a>
          <div className="navbar__mobile-divider" />
          {isAuthenticated ? (
            <>
              <Link to="/dashboard" className="navbar__mobile-link">Dashboard</Link>
              <Link to="/profile" className="navbar__mobile-link">Profile</Link>
              <button onClick={handleLogout} className="navbar__mobile-link navbar__mobile-link--danger">
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="navbar__mobile-link">Sign In</Link>
              <Link to="/register" className="btn btn-primary" style={{ width: '100%' }}>
                Get Started
              </Link>
            </>
          )}
        </div>
      )}
    </nav>
  );
}
