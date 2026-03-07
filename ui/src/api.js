import axios from 'axios';

// API configuration
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3001';
const API_KEY = process.env.REACT_APP_API_KEY || 'test-api-key';

/**
 * Verify a product URL
 * @param {string} url - Product URL to verify
 * @param {string} language - Language for explanation (en or hi)
 * @returns {Promise<Object>} Verification result
 */
export async function verifyProduct(url, language = 'en') {
  try {
    const response = await axios.post(
      `${API_BASE_URL}/api/v1/verify`,
      {
        url,
        language
      },
      {
        headers: {
          'Content-Type': 'application/json',
          'X-Api-Key': API_KEY
        }
      }
    );

    return response.data;
  } catch (error) {
    if (error.response) {
      // Server responded with error
      throw new Error(error.response.data.message || 'Verification failed');
    } else if (error.request) {
      // Request made but no response
      throw new Error('No response from server. Please check your connection.');
    } else {
      // Error setting up request
      throw new Error('Failed to send request. Please try again.');
    }
  }
}
