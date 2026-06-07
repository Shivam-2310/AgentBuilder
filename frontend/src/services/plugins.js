import api from './api';

const pluginService = {
  async list() {
    return api.get('/plugins', true);
  },
};

export default pluginService;
