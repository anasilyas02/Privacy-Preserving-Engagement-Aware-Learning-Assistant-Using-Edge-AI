import axios from 'axios';

// Configuration
const BACKEND_URL = 'http://localhost:8501';

// Create axios instance
const api = axios.create({
  baseURL: BACKEND_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for debugging
api.interceptors.request.use(request => {
  console.log('📤 API Request:', request.method?.toUpperCase(), request.url);
  return request;
});

// Response interceptor for debugging
api.interceptors.response.use(
  response => {
    console.log('📥 API Response:', response.status, response.config.url);
    return response;
  },
  error => {
    console.error('❌ API Error:', error.message, error.config?.url);
    if (error.code === 'ECONNREFUSED') {
      console.error('❌ Backend is not running! Start it with: python app.py');
    }
    return Promise.reject(error);
  }
);

// API functions
export const checkBackendHealth = async () => {
  try {
    const response = await api.get('/api/health');
    console.log('✅ Backend health:', response.data);
    return response.data;
  } catch (error) {
    console.error('❌ Backend health check failed:', error.message);
    throw error;
  }
};

export const focusAPI = {
  startSession: async (userId = 'anonymous') => {
    try {
      const response = await api.post('/api/focus/start', { userId });
      return response.data;
    } catch (error) {
      console.error('❌ Failed to start session:', error);
      throw error;
    }
  },

  endSession: async (sessionId) => {
    try {
      const response = await api.post('/api/focus/end', { sessionId });
      return response.data;
    } catch (error) {
      console.error('❌ Failed to end session:', error);
      throw error;
    }
  },

  processFrame: async (sessionId) => {
    try {
      const response = await api.post('/api/focus/process-frame', { sessionId });
      return response.data;
    } catch (error) {
      console.error('❌ Failed to process frame:', error);
      throw error;
    }
  },

  getSessionStats: async (sessionId) => {
    try {
      const response = await api.get(`/api/focus/stats/${sessionId}`);
      return response.data;
    } catch (error) {
      console.error('❌ Failed to get stats:', error);
      throw error;
    }
  }
};

export default api;