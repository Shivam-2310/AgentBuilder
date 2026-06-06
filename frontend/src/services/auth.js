import api from './api';

/**
 * Auth service — wraps API calls for authentication operations.
 */
const authService = {
  async register({ email, username, password, full_name }) {
    const data = await api.post('/auth/register', {
      email,
      username,
      password,
      full_name: full_name || null,
    });
    return data;
  },

  async login({ email, password }) {
    const data = await api.post('/auth/login', { email, password });
    api.setTokens(data.access_token, data.refresh_token);
    return data;
  },

  logout() {
    api.clearTokens();
  },

  async getProfile() {
    const data = await api.get('/users/me', true);
    return data.data;
  },

  async updateProfile(updates) {
    const data = await api.patch('/users/me', updates, true);
    return data.data;
  },

  async changePassword(currentPassword, newPassword) {
    return api.post('/users/me/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    }, true);
  },

  isAuthenticated() {
    return !!api.getAccessToken();
  },
};

export default authService;
