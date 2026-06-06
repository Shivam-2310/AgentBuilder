import { useState } from 'react';
import { useAuth } from '../../contexts/AuthContext';
import { User, Mail, Building, FileText, Save, Check, AlertCircle } from 'lucide-react';
import './Profile.css';

export default function Profile() {
  const { user, updateProfile } = useAuth();
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    bio: user?.bio || '',
    company: user?.company || '',
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setSaved(false);
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');

    const result = await updateProfile(form);
    if (result.success) {
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } else {
      setError(result.error);
    }
    setSaving(false);
  };

  return (
    <div className="profile-page">
      <div className="container">
        <div className="profile-page__header animate-fade-in-up">
          <h1 className="profile-page__title">Profile Settings</h1>
          <p className="profile-page__subtitle">Manage your account information</p>
        </div>

        <div className="profile-layout">
          {/* Profile Card */}
          <div className="profile-card glass animate-fade-in-up delay-1">
            <div className="profile-card__avatar">
              {user?.full_name?.[0] || user?.username?.[0] || '?'}
            </div>
            <h2 className="profile-card__name">{user?.full_name || user?.username}</h2>
            <span className="profile-card__username">@{user?.username}</span>
            <span className="profile-card__email">{user?.email}</span>
            <div className="profile-card__badge">
              {user?.is_verified ? (
                <span className="profile-badge profile-badge--verified">
                  <Check size={12} /> Verified
                </span>
              ) : (
                <span className="profile-badge profile-badge--unverified">
                  <AlertCircle size={12} /> Unverified
                </span>
              )}
            </div>
            <div className="profile-card__meta">
              <span>Joined {new Date(user?.created_at).toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}</span>
            </div>
          </div>

          {/* Edit Form */}
          <div className="profile-form-card glass animate-fade-in-up delay-2">
            <h2 className="profile-form-card__title">Edit Profile</h2>

            {error && (
              <div className="auth-card__error">{error}</div>
            )}

            {saved && (
              <div className="profile-success">
                <Check size={16} /> Profile updated successfully
              </div>
            )}

            <form onSubmit={handleSubmit} className="profile-form">
              <div className="form-group">
                <label className="form-label" htmlFor="profile-name">Full Name</label>
                <div className="auth-input-wrapper">
                  <User size={16} className="auth-input-icon" />
                  <input
                    id="profile-name"
                    name="full_name"
                    type="text"
                    className="form-input auth-input"
                    placeholder="Your full name"
                    value={form.full_name}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="profile-bio">Bio</label>
                <textarea
                  id="profile-bio"
                  name="bio"
                  className="form-input profile-textarea"
                  placeholder="Tell us a bit about yourself..."
                  value={form.bio}
                  onChange={handleChange}
                  rows={4}
                  maxLength={500}
                />
                <span className="profile-char-count">{form.bio.length}/500</span>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="profile-company">Company</label>
                <div className="auth-input-wrapper">
                  <Building size={16} className="auth-input-icon" />
                  <input
                    id="profile-company"
                    name="company"
                    type="text"
                    className="form-input auth-input"
                    placeholder="Where do you work?"
                    value={form.company}
                    onChange={handleChange}
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Email</label>
                <div className="auth-input-wrapper">
                  <Mail size={16} className="auth-input-icon" />
                  <input
                    type="email"
                    className="form-input auth-input profile-input--disabled"
                    value={user?.email || ''}
                    disabled
                  />
                </div>
                <span className="form-hint">Email cannot be changed</span>
              </div>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={saving}
                id="profile-save"
              >
                {saving ? (
                  <div className="spinner" />
                ) : (
                  <>
                    <Save size={16} />
                    Save Changes
                  </>
                )}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
