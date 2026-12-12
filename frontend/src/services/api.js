import axios from 'axios'

// In Vite dev mode, use relative paths so Vite's proxy forwards /api to 127.0.0.1:8000
// (avoids CORS and Windows localhost IPv6 ::1 vs 127.0.0.1 issues).
const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.DEV ? '' : 'http://127.0.0.1:8000')

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/**
 * Fetch available Narrow Therapeutic Index drugs from backend.
 * @returns {Promise<Array>} List of drugs
 */
export const getDrugs = async () => {
  const response = await apiClient.get('/api/drugs')
  return response.data
}

/**
 * Submit patient data to the calculation engine.
 * @param {Object} patientData - Patient vitals and drug selection
 * @returns {Promise<Object>} Calculation result with CrCl, dose and warning info
 */
export const calculateDose = async (patientData) => {
  const response = await apiClient.post('/api/calculate', patientData)
  return response.data
}
