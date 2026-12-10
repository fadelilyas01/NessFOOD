import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { getPaymentSuccess } from '../services/paymentService';
import { useCart } from '../context/useCart';
import '../styles/PaymentResult.css';

export default function PaymentSuccess() {
    const [searchParams] = useSearchParams();
    const [order, setOrder] = useState(null);
    const [error, setError] = useState(null);
    const [loading, setLoading] = useState(true);
    const { clearCart } = useCart();

    useEffect(() => {
        const controller = new AbortController();
        const orderNumber = searchParams.get('order');
        const sessionId = searchParams.get('session_id');

        // Purge sensitive Stripe session_id and order number from URL history immediately
        if (orderNumber || sessionId) {
            window.history.replaceState({}, document.title, window.location.pathname);
        }

        const loadOrder = async () => {
            if (!orderNumber) {
                setError('Impossible de vérifier la commande : référence manquante.');
                setLoading(false);
                return;
            }

            try {
                const data = await getPaymentSuccess(orderNumber, sessionId, controller.signal);
                if (data?.order) {
                    setOrder(data.order);
                    clearCart();
                } else {
                    setError('La confirmation de votre paiement n\'a pas encore pu être vérifiée.');
                }
            } catch (err) {
                if (err?.name !== 'CanceledError' && err?.code !== 'ERR_CANCELED') {
                    setError(
                        'Nous n\'avons pas pu confirmer votre paiement pour le moment. ' +
                        'Vérifiez votre historique de commandes ou contactez notre support.'
                    );
                }
            } finally {
                if (!controller.signal.aborted) {
                    setLoading(false);
                }
            }
        };

        loadOrder();
        return () => controller.abort();
    }, [searchParams, clearCart]);

    if (loading) {
        return (
            <main className="payment-result-page">
                <div className="container">
                    <div className="result-card loading">
                        <div className="spinner"></div>
                        <p>Vérification du paiement...</p>
                    </div>
                </div>
            </main>
        );
    }

    // Fail-secure: never render payment success without server verification
    if (error || !order) {
        return (
            <main className="payment-result-page cancel">
                <div className="container">
                    <div className="result-card">
                        <h1>Vérification requise</h1>
                        <p className="result-subtitle">
                            {error || 'Impossible de vérifier le statut de votre commande.'}
                        </p>
                        <div className="result-actions">
                            <Link to="/commandes" className="btn btn-primary">
                                Voir mes commandes
                            </Link>
                            <Link to="/contact" className="btn btn-secondary">
                                Contacter le support
                            </Link>
                        </div>
                    </div>
                </div>
            </main>
        );
    }

    return (
        <main className="payment-result-page success">
            <div className="container">
                <div className="result-card">
                    <div className="result-icon success-icon">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z" />
                        </svg>
                    </div>

                    <h1>Paiement réussi !</h1>
                    <p className="result-subtitle">
                        Merci pour votre commande. Un email de confirmation vous a été envoyé.
                    </p>

                    <div className="order-details">
                        <div className="order-row">
                            <span>Numéro de commande</span>
                            <strong>#{order.order_number}</strong>
                        </div>
                        <div className="order-row">
                            <span>Total payé</span>
                            <strong>{parseFloat(order.total).toFixed(2)} $CAD</strong>
                        </div>
                        <div className="order-row">
                            <span>Livraison estimée</span>
                            <strong>2-3 jours ouvrés</strong>
                        </div>
                    </div>

                    <div className="result-actions">
                        <Link to="/" className="btn btn-primary">
                            Retour à l'accueil
                        </Link>
                        <Link to="/boutique" className="btn btn-secondary">
                            Continuer mes achats
                        </Link>
                    </div>
                </div>
            </div>
        </main>
    );
}
