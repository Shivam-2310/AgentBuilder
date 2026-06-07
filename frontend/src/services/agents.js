import api from './api';

const agentService = {
  async list(params = {}) {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.type) query.set('type', params.type);
    if (params.status) query.set('status', params.status);
    if (params.offset !== undefined) query.set('offset', params.offset);
    if (params.limit) query.set('limit', params.limit);
    const qs = query.toString();
    return api.get(`/agents${qs ? '?' + qs : ''}`, true);
  },

  async get(id) {
    return api.get(`/agents/${id}`, true);
  },

  async create(data) {
    return api.post('/agents', data, true);
  },

  async update(id, data) {
    return api.patch(`/agents/${id}`, data, true);
  },

  async delete(id) {
    return api.delete(`/agents/${id}`, true);
  },

  async clone(id) {
    return api.post(`/agents/${id}/clone`, {}, true);
  },

  async disable(id) {
    return api.post(`/agents/${id}/disable`, {}, true);
  },

  async enable(id) {
    return api.post(`/agents/${id}/enable`, {}, true);
  },

  async exportConfig(id) {
    return api.get(`/agents/${id}/export`, true);
  },

  // Knowledge
  async getKnowledge(id) {
    return api.get(`/agents/${id}/knowledge`, true);
  },

  async uploadDocument(id, file) {
    const formData = new FormData();
    formData.append('file', file);
    const token = api.getAccessToken();
    const response = await fetch(`${api.baseUrl}/agents/${id}/knowledge/documents`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || 'Upload failed');
    }
    return response.json();
  },

  async listDocuments(id) {
    return api.get(`/agents/${id}/knowledge/documents`, true);
  },

  async deleteDocument(agentId, docId) {
    return api.delete(`/agents/${agentId}/knowledge/documents/${docId}`, true);
  },

  async reindex(id) {
    return api.post(`/agents/${id}/knowledge/reindex`, {}, true);
  },

  // Branding
  async getBranding(id) {
    return api.get(`/agents/${id}/branding`, true);
  },

  async updateBranding(id, data) {
    return api.put(`/agents/${id}/branding`, data, true);
  },

  // Build
  async triggerBuild(id) {
    return api.post(`/agents/${id}/build`, {}, true);
  },

  async getBuildJobs(id) {
    return api.get(`/agents/${id}/build/jobs`, true);
  },

  async getBuildJob(agentId, jobId) {
    return api.get(`/agents/${agentId}/build/jobs/${jobId}`, true);
  },

  // Analytics
  async getAgentOverview(id) {
    return api.get(`/agents/${id}/analytics/overview`, true);
  },

  async getAgentUsage(id, days = 30) {
    return api.get(`/agents/${id}/analytics/usage?days=${days}`, true);
  },
};

export default agentService;
