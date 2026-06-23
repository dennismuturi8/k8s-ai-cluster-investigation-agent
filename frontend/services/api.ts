/**
 * Axios API client - pre-configured with the backend base URL.
 * Import this instance wherever you need to make API calls.
 */

import axios from 'axios';
import { getApiUrl } from '@/lib/config';

const apiClient = axios.create({
  baseURL: getApiUrl(),
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

export default apiClient;
