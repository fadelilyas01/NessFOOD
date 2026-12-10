import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import * as api from '../services/api';
import SkeletonLoader from '../components/SkeletonLoader';
import '../styles/OrderHistory.css';

export default function OrderHistory() {
    const [orders, setOrders] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetchOrders = useCallback(async () => {
        setLoading(true);
        setError(null);
        try {
            const data = await api.getOrders();
            setOrders(data.results || data || []);
        } catch {
            setError('Impossible de charger votre historique de commandes pour le moment.');
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchOrders();
    }, [fetchOrders]);

    if (loading) {
        return (
            <main className="order-history-page section">
                <div className="container">
                    <h1>Historique des commandes</h1>
                    <div style={{ marginTop: 'var(--space-6)' }}>
                        <SkeletonLoader type="card" count={3} />
                    </div>
                </div>
            </main>
        );
    }

    if (error) {
        return (
            <main className="order-history-page section">
                <div className="container text-center">
                    <h1>Historique des commandes</h1>
                    <p className="text-gray" role="alert" style={{ marginTop: 'var(--space-4)' }}>
                        {error}
                    </p>
                    <button
                        type="button"
                        className="btn btn-primary"
                        style={{ marginTop: 'var(--space-4)' }}
                        onClick={fetchOrders}
                    >
                        Réessayer
                    </button>
                </div>
            </main>
        );
    }

    return (
        <main className="order-history-page section">
            <div className="container">
                <h1>Historique des commandes</h1>
                {orders.length === 0 ? (
                    <div className="no-orders text-center">
                        <p>Vous n&apos;avez pas encore passé de commande.</p>
                        <Link to="/boutique" className="btn btn-primary" style={{ marginTop: 'var(--space-4)' }}>
                            Commencer mes achats
                        </Link>
                    </div>
                ) : (
                    <div className="orders-list">
                        {orders.map((order) => {
                            const totalValue = Number(order.total ?? order.total_amount ?? 0);
                            return (
                                <div key={order.id} className="order-card">
                                    <div className="order-header">
                                        <h3>Commande #{order.order_number}</h3>
                                        <span className={`status-badge status-${order.status?.toLowerCase()}`}>
                                            {order.status_display || order.status}
                                        </span>
                                    </div>
                                    <div className="order-details tabular-nums">
                                        <p>Date : {new Date(order.created_at).toLocaleDateString('fr-CA')}</p>
                                        <p>Total : <strong>{totalValue.toFixed(2)} $CAD</strong></p>
                                    </div>
                                    {order.items?.length > 0 && (
                                        <div className="order-items">
                                            <ul>
                                                {order.items.map((item) => {
                                                    const unitPrice = Number(item.product_price ?? item.price ?? 0);
                                                    return (
                                                        <li key={item.id} className="tabular-nums">
                                                            {item.quantity}x {item.product_name} — {unitPrice.toFixed(2)} $CAD
                                                        </li>
                                                    );
                                                })}
                                            </ul>
                                        </div>
                                    )}
                                </div>
                            );
                        })}
                    </div>
                )}
            </div>
        </main>
    );
}
