import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { Mail, Lock, User, AtSign, ArrowRight, Eye, EyeOff } from 'lucide-react';
import './Auth.css';

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    email: '',
    username: '',
    full_name: '',
    password: '',
    confirmPassword: '',
  });
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setError('');
  };

  const validate = () => {
    // Email
    if (!form.email.includes('@') || !form.email.includes('.')) {
      return 'Please enter a valid email address';
    }

    // Username pattern (must match backend: ^[a-zA-Z0-9_-]+$)
    if (!/^[a-zA-Z0-9_-]+$/.test(form.username)) {
      return 'Username can only contain letters, numbers, underscores, and hyphens';
    }

    if (form.username.length < 3) {
      return 'Username must be at least 3 characters';
    }

    // Password
    if (form.password.length < 8) {
      return 'Password must be at least 8 characters';
    }

    if (form.password !== form.confirmPassword) {
      return 'Passwords do not match';
    }

    return null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      setLoading(false);
      return;
    }

    const result = await register({
      email: form.email.trim(),
      username: form.username.trim(),
      full_name: form.full_name.trim() || null,
      password: form.password,
    });

    if (result.success) {
      navigate('/dashboard');
    } else {
      setError(result.error);
    }
    setLoading(false);
  };

  return (
    <div className="auth-page">
      <div className="auth-page__bg">
        <div className="landing__orb landing__orb--1" />
        <div className="landing__orb landing__orb--2" />
      </div>

      <div className="auth-card glass animate-fade-in-up">
        <div className="auth-card__header">
          <h1 className="auth-card__title">Create your account</h1>
          <p className="auth-card__subtitle">Start building intelligent agents today</p>
        </div>

        {error && (
          <div className="auth-card__error" id="register-error">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="auth-form">
          <div className="auth-form__row">
            <div className="form-group">
              <label className="form-label" htmlFor="register-name">Full Name</label>
              <div className="auth-input-wrapper">
                <User size={16} className="auth-input-icon" />
                <input
                  id="register-name"
                  name="full_name"
                  type="text"
                  className="form-input auth-input"
                  placeholder="John Doe"
                  value={form.full_name}
                  onChange={handleChange}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="register-username">Username</label>
              <div className="auth-input-wrapper">
                <AtSign size={16} className="auth-input-icon" />
                <input
                  id="register-username"
                  name="username"
                  type="text"
                  className="form-input auth-input"
                  placeholder="johndoe"
                  value={form.username}
                  onChange={handleChange}
                  required
                  minLength={3}
                />
              </div>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="register-email">Email</label>
            <div className="auth-input-wrapper">
              <Mail size={16} className="auth-input-icon" />
              <input
                id="register-email"
                name="email"
                type="email"
                className="form-input auth-input"
                placeholder="you@example.com"
                value={form.email}
                onChange={handleChange}
                required
              />
            </div>
          </div>

          <div className="auth-form__row">
            <div className="form-group">
              <label className="form-label" htmlFor="register-password">Password</label>
              <div className="auth-input-wrapper">
                <Lock size={16} className="auth-input-icon" />
                <input
                  id="register-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  className="form-input auth-input"
                  placeholder="Min 8 characters"
                  value={form.password}
                  onChange={handleChange}
                  required
                  minLength={8}
                />
                <button
                  type="button"
                  className="auth-input-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  tabIndex={-1}
                >
                  {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="register-confirm">Confirm Password</label>
              <div className="auth-input-wrapper">
                <Lock size={16} className="auth-input-icon" />
                <input
                  id="register-confirm"
                  name="confirmPassword"
                  type={showPassword ? 'text' : 'password'}
                  className="form-input auth-input"
                  placeholder="Confirm password"
                  value={form.confirmPassword}
                  onChange={handleChange}
                  required
                />
              </div>
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg auth-submit"
            disabled={loading}
            id="register-submit"
          >
            {loading ? <div className="spinner" /> : <>Create Account <ArrowRight size={18} /></>}
          </button>
        </form>

        <p className="auth-card__footer">
          Already have an account?{' '}
          <Link to="/login" className="auth-card__link" id="register-login-link">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
