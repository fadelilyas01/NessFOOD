import { apiClient } from './apiClient';

/**
 * Sends a contact form submission to the backend.
 * @param {Object} contactData { name, email, subject, message }
 */
export async function sendContactForm(contactData) {
    try {
        const response = await apiClient.post('/core/contact/', contactData);
        return response.data;
    } catch (error) {
        throw new Error(error.response?.data?.error || 'Erreur lors de l\'envoi du message');
    }
}
