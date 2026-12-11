import { apiClient } from './apiClient';

/**
 * Sends a contact form submission to the backend.
 * @param {Object} contactData { name, email, subject, message, website }
 */
export async function sendContactForm(contactData) {
    try {
        const response = await apiClient.post('/core/contact/', contactData);
        return response.data;
    } catch (error) {
        throw new Error(error.response?.data?.error || 'Erreur lors de l\'envoi du message');
    }
}

export async function getManagerProposals(statusFilter = '') {
    const params = statusFilter ? { status: statusFilter } : {};
    const response = await apiClient.get('/core/manager/proposals/', { params });
    return response.data;
}

export async function generateManagerProposal() {
    const response = await apiClient.post('/core/manager/proposals/generate/', {});
    return response.data;
}

export async function decideManagerProposal(proposalId, decision, managerNotes = '') {
    const response = await apiClient.post(`/core/manager/proposals/${proposalId}/decide/`, {
        decision,
        manager_notes: managerNotes,
    });
    return response.data;
}
