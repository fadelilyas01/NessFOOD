/**
 * Service de paiement Stripe pour le Frontend
 * Gère les appels API de paiement et la redirection Stripe Checkout sécurisée
 */

import { apiClient } from './apiClient';

const ALLOWED_STRIPE_HOSTS = new Set(['checkout.stripe.com']);

/**
 * Valide que l'URL de redirection appartient bien à Stripe Checkout en HTTPS.
 * Prévient les attaques Open Redirect (CWE-601) et javascript: URI.
 * @param {string} rawUrl
 * @returns {string}
 */
export function validateStripeCheckoutUrl(rawUrl) {
    if (typeof rawUrl !== 'string' || !rawUrl) {
        throw new Error('URL de paiement invalide.');
    }
    let parsed;
    try {
        parsed = new URL(rawUrl);
    } catch {
        throw new Error('URL de paiement malformée.');
    }
    if (parsed.protocol !== 'https:' || !ALLOWED_STRIPE_HOSTS.has(parsed.hostname)) {
        throw new Error('Destination de paiement non autorisée.');
    }
    return parsed.toString();
}

/**
 * Obtenir la configuration Stripe
 */
export async function getPaymentConfig() {
    const response = await apiClient.get('/payments/config/');
    return response.data;
}

/**
 * Créer une session de paiement et rediriger vers Stripe
 * @param {string} orderNumber - Numéro de commande à payer
 */
export async function createCheckoutSession(orderNumber) {
    try {
        const idempotencyKey = crypto.randomUUID();
        const response = await apiClient.post(
            '/payments/checkout/',
            { order_number: orderNumber },
            { headers: { 'Idempotency-Key': idempotencyKey } }
        );
        const safeUrl = validateStripeCheckoutUrl(response.data?.checkout_url);
        window.location.href = safeUrl;
    } catch (error) {
        throw new Error(
            error.response?.data?.error ||
            'Impossible d\'initialiser le paiement pour le moment. Veuillez réessayer.'
        );
    }
}

/**
 * Vérifier le statut du paiement pour une commande
 * @param {string} orderNumber - Numéro de commande à vérifier
 */
export async function checkPaymentStatus(orderNumber) {
    try {
        const response = await apiClient.get(`/payments/status/${encodeURIComponent(orderNumber)}/`);
        return response.data;
    } catch {
        throw new Error('Erreur lors de la vérification du paiement.');
    }
}

/**
 * Obtenir les détails du succès de paiement
 * @param {string} orderNumber - Numéro de commande
 * @param {string} sessionId - ID de session Stripe (optionnel)
 * @param {AbortSignal} signal - Signal d'annulation optionnel
 */
export async function getPaymentSuccess(orderNumber, sessionId = null, signal = undefined) {
    const params = { order: orderNumber };
    if (sessionId) {
        params.session_id = sessionId;
    }

    const response = await apiClient.get('/payments/success/', { params, signal });
    return response.data;
}

/**
 * Obtenir l'historique de paiement de l'utilisateur
 */
export async function getPaymentHistory() {
    try {
        const response = await apiClient.get('/payments/history/');
        return response.data;
    } catch {
        throw new Error('Erreur lors de la récupération de l\'historique.');
    }
}

/**
 * Créer une commande et initier le paiement
 * @param {Object} shippingInfo - Informations de livraison
 */
export async function createOrderAndPay(shippingInfo) {
    try {
        const idempotencyKey = crypto.randomUUID();
        const orderResponse = await apiClient.post('/orders/create/', shippingInfo, {
            headers: { 'Idempotency-Key': idempotencyKey },
        });
        const orderNumber = orderResponse.data.order.order_number;

        await createCheckoutSession(orderNumber);
    } catch (error) {
        throw new Error(
            error.response?.data?.error ||
            'Erreur lors de la création de la commande. Veuillez réessayer.'
        );
    }
}
