import api from './api';

const providerService = {
  async list() {
    return api.get('/providers', true);
  },

  async add(data) {
    return api.post('/providers', data, true);
  },

  async delete(id) {
    return api.delete(`/providers/${id}`, true);
  },

  async testConnection(provider, apiKey) {
    return api.post('/providers/test', { provider, api_key: apiKey }, true);
  },
};

export default providerService;
