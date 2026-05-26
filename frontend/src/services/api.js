import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || '/api',
  timeout: 60000,
});

let authToken = null;
let storeId = null;

export const setAuthToken = (token) => {
  authToken = token;
};

export const setStoreId = (id) => {
  storeId = id;
};

api.interceptors.request.use((config) => {
  if (authToken) {
    config.headers.Authorization = `Bearer ${authToken}`;
  }
  if (storeId) {
    config.headers['X-Store-Id'] = storeId;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('optiflow_token');
      localStorage.removeItem('optiflow_store');
      window.location.reload();
    }
    return Promise.reject(err);
  }
);

export const login = (username, password) =>
  api.post('/auth/login', { username, password }).then((r) => r.data);

export const fetchMe = () => api.get('/auth/me').then((r) => r.data);

export const fetchStores = () => api.get('/stores').then((r) => r.data);

export const fetchDashboard = () => api.get('/dashboard').then((r) => r.data);

export const fetchMaterials = () => api.get('/materials').then((r) => r.data);

export const uploadSalesData = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/upload_data', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then((r) => r.data);
};

export const runModel = (payload) => api.post('/run_model', payload).then((r) => r.data);

export const generateReport = (results) =>
  api.post('/generate_report', { results }, { responseType: 'blob' }).then((r) => r.data);

export default api;
