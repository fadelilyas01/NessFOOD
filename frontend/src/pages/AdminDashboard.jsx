import { useState, useEffect, useCallback } from 'react';
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
    LineChart, Line, Cell
} from 'recharts';
import { motion } from 'framer-motion'; // eslint-disable-line no-unused-vars
import { toast } from 'react-hot-toast';
import * as orderService from '../services/orders.service';
import * as coreService from '../services/core.service';
import SkeletonLoader from '../components/SkeletonLoader';
import '../styles/AdminDashboard.css';

const COLORS = ['#F77F00', '#009E60', '#3B82F6', '#8B5CF6', '#EAB308'];

const ORDER_STATUS_OPTIONS = [
    { value: 'pending', label: 'En attente' },
    { value: 'paid', label: 'Payée' },
    { value: 'preparing', label: 'En préparation' },
    { value: 'shipped', label: 'Expédiée' },
    { value: 'delivered', label: 'Livrée' },
    { value: 'cancelled', label: 'Annulée' },
];

export default function AdminDashboard() {
    const [data, setData] = useState(null);
    const [orders, setOrders] = useState([]);
    const [proposals, setProposals] = useState([]);
    const [generatingAI, setGeneratingAI] = useState(false);
    const [decidingId, setDecidingId] = useState(null);
    const [statusFilter, setStatusFilter] = useState('');
    const [updatingOrder, setUpdatingOrder] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const fetchDashboard = useCallback(async () => {
        setError(null);
        try {
            const [analytics, ordersResp, proposalsResp] = await Promise.all([
                orderService.getAnalytics(),
                orderService.getAdminOrders(statusFilter),
                coreService.getManagerProposals(),
            ]);
            setData(analytics);
            setOrders(Array.isArray(ordersResp) ? ordersResp : ordersResp?.results || []);
            setProposals(Array.isArray(proposalsResp) ? proposalsResp : []);
        } catch {
            setError('Impossible de charger les statistiques et commandes.');
        } finally {
            setLoading(false);
        }
    }, [statusFilter]);

    useEffect(() => {
        fetchDashboard();
    }, [fetchDashboard]);

    const handleGenerateAI = async () => {
        if (generatingAI) return;
        setGeneratingAI(true);
        try {
            const res = await coreService.generateManagerProposal();
            toast.success(res.message || 'Analyse IA générée.');
            await fetchDashboard();
        } catch {
            toast.error('Impossible de lancer l\'analyse IA pour le moment.');
        } finally {
            setGeneratingAI(false);
        }
    };

    const handleDecision = async (proposalId, decision) => {
        setDecidingId(proposalId);
        try {
            await coreService.decideManagerProposal(proposalId, decision);
            toast.success(decision === 'approved' ? 'Proposition approuvée.' : 'Proposition rejetée.');
            await fetchDashboard();
        } catch {
            toast.error('Impossible d\'enregistrer votre décision.');
        } finally {
            setDecidingId(null);
        }
    };

    const handleStatusChange = async (orderNumber, newStatus) => {
        setUpdatingOrder(orderNumber);
        try {
            await orderService.updateAdminOrderStatus(orderNumber, newStatus);
            toast.success(`Commande #${orderNumber} mise à jour.`);
            await fetchDashboard();
        } catch {
            toast.error('Impossible de mettre à jour le statut de cette commande.');
        } finally {
            setUpdatingOrder(null);
        }
    };

    if (loading) {
        return (
            <div className="admin-dashboard-page container section">
                <h1>Tableau de Bord Admin</h1>
                <div style={{ marginTop: '20px' }}>
                    <SkeletonLoader type="card" count={3} />
                </div>
            </div>
        );
    }

    if (error) {
        return <div className="container section"><p className="error-msg">{error}</p></div>;
    }

    return (
        <div className="admin-dashboard-page container section">
            <motion.div
                className="dashboard-header"
                initial={{ opacity: 0, y: -20 }}
                animate={{ opacity: 1, y: 0 }}
            >
                <h1>Tableau de Bord Analytics</h1>
                <p>Aperçu des performances de Ness Food sur les 30 derniers jours.</p>
            </motion.div>

            {/* Summary Cards */}
            <div className="stats-grid">
                <motion.div
                    className="stat-card"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                >
                    <h3>Chiffre d'Affaires (30J)</h3>
                    <p className="stat-value">{data.summary.revenue_30d.toFixed(2)}$</p>
                </motion.div>
                <motion.div
                    className="stat-card"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.1 }}
                >
                    <h3>Commandes Payées (30J)</h3>
                    <p className="stat-value">{data.summary.orders_30d}</p>
                </motion.div>
                <motion.div
                    className="stat-card"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.2 }}
                >
                    <h3>Panier Moyen</h3>
                    <p className="stat-value">
                        {data.summary.orders_30d > 0
                            ? (data.summary.revenue_30d / data.summary.orders_30d).toFixed(2)
                            : '0.00'}$
                    </p>
                </motion.div>
            </div>

            <div className="charts-grid">
                {/* Revenue Line Chart */}
                <motion.div
                    className="chart-container"
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.3 }}
                >
                    <h3>Évolution des Ventes (7 derniers jours)</h3>
                    <div className="chart-wrapper">
                        <ResponsiveContainer width="100%" height={300}>
                            <LineChart data={data.daily_revenue}>
                                <CartesianGrid strokeDasharray="3 3" />
                                <XAxis dataKey="date" />
                                <YAxis />
                                <Tooltip />
                                <Line type="monotone" dataKey="revenue" stroke="#e67e22" strokeWidth={3} dot={{ r: 6 }} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </motion.div>

                {/* Top Products Bar Chart */}
                <motion.div
                    className="chart-container"
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.4 }}
                >
                    <h3>Top 5 Produits (Volume)</h3>
                    <div className="chart-wrapper">
                        <ResponsiveContainer width="100%" height={300}>
                            <BarChart data={data.top_products}>
                                <CartesianGrid strokeDasharray="3 3" />
                                <XAxis dataKey="name" />
                                <YAxis />
                                <Tooltip />
                                <Bar dataKey="quantity" fill="#e67e22">
                                    {data.top_products.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                    ))}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </motion.div>
            </div>

            {/* AI Manager Assistant (Human-in-the-Loop) */}
            <motion.div
                className="top-products-table"
                style={{ marginTop: 'var(--space-8)' }}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4, ease: [0.16, 1, 0.3, 1] }}
            >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
                    <div>
                        <h3 style={{ margin: 0 }}>Assistant IA Manager — Validation Humaine</h3>
                        <p className="text-gray" style={{ margin: '4px 0 0', fontSize: '0.88rem' }}>
                            L&apos;assistant analyse les stocks, avis et alertes honeypot, puis vous envoie un courriel pour validation humaine.
                        </p>
                    </div>
                    <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={generatingAI}
                        onClick={handleGenerateAI}
                    >
                        {generatingAI ? 'Analyse en cours...' : 'Lancer une analyse IA & notifier par courriel'}
                    </button>
                </div>

                {proposals.length === 0 ? (
                    <p className="text-gray" style={{ padding: 'var(--space-3) 0' }}>
                        Aucune proposition IA pour le moment. Cliquez sur « Lancer une analyse IA » pour générer un briefing.
                    </p>
                ) : (
                    <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
                        {proposals.slice(0, 6).map((prop) => (
                            <div
                                key={prop.id}
                                style={{
                                    border: '1px solid var(--color-beige-dark)',
                                    borderRadius: '12px',
                                    padding: '16px',
                                    background: 'var(--color-beige)',
                                }}
                            >
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '8px' }}>
                                    <span className="badge badge-orange">{prop.proposal_type_display}</span>
                                    <span className={`badge ${prop.status === 'approved' ? 'badge-green' : 'badge-orange'}`}>
                                        {prop.status_display}
                                    </span>
                                </div>
                                <h4 style={{ margin: '0 0 6px', fontSize: '1rem' }}>{prop.title}</h4>
                                <p style={{ margin: '0 0 8px', fontSize: '0.9rem' }}>{prop.summary}</p>
                                <p style={{ margin: '0 0 12px', fontSize: '0.88rem', fontWeight: 600, color: 'var(--color-green)' }}>
                                    Action suggérée : {prop.suggested_action}
                                </p>
                                {prop.status === 'pending' ? (
                                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                                        <button
                                            type="button"
                                            className="btn btn-green btn-sm"
                                            disabled={decidingId === prop.id}
                                            onClick={() => handleDecision(prop.id, 'approved')}
                                        >
                                            Approuver
                                        </button>
                                        <button
                                            type="button"
                                            className="btn btn-secondary btn-sm"
                                            disabled={decidingId === prop.id}
                                            onClick={() => handleDecision(prop.id, 'rejected')}
                                        >
                                            Rejeter
                                        </button>
                                    </div>
                                ) : (
                                    <span className="text-gray" style={{ fontSize: '0.78rem' }}>
                                        Traité par {prop.reviewed_by_email || 'Manager'}
                                    </span>
                                )}
                            </div>
                        ))}
                    </div>
                )}
            </motion.div>

            {/* Live Orders Management Table */}
            <motion.div
                className="top-products-table"
                style={{ marginTop: 'var(--space-8)' }}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.45, ease: [0.16, 1, 0.3, 1] }}
            >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
                    <h3 style={{ margin: 0 }}>Gestion des commandes en direct</h3>
                    <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                        {[
                            { value: '', label: 'Toutes' },
                            { value: 'paid', label: 'Payées' },
                            { value: 'preparing', label: 'En préparation' },
                            { value: 'shipped', label: 'Expédiées' },
                            { value: 'delivered', label: 'Livrées' },
                        ].map((tab) => (
                            <button
                                key={tab.value || 'all'}
                                type="button"
                                className={`btn btn-sm ${statusFilter === tab.value ? 'btn-primary' : 'btn-secondary'}`}
                                onClick={() => setStatusFilter(tab.value)}
                            >
                                {tab.label}
                            </button>
                        ))}
                    </div>
                </div>
                <div className="table-responsive">
                    {orders.length === 0 ? (
                        <p className="text-gray" style={{ padding: 'var(--space-4) 0' }}>
                            Aucune commande pour ce filtre.
                        </p>
                    ) : (
                        <table className="admin-table">
                            <thead>
                                <tr>
                                    <th>Commande</th>
                                    <th>Date</th>
                                    <th>Articles</th>
                                    <th>Total</th>
                                    <th>Statut</th>
                                </tr>
                            </thead>
                            <tbody>
                                {orders.slice(0, 15).map((order) => (
                                    <tr key={order.id}>
                                        <td className="tabular-nums"><strong>#{order.order_number}</strong></td>
                                        <td className="tabular-nums">{new Date(order.created_at).toLocaleDateString('fr-CA')}</td>
                                        <td className="tabular-nums">{order.items_count}</td>
                                        <td className="tabular-nums"><strong>{Number(order.total || 0).toFixed(2)} $CAD</strong></td>
                                        <td>
                                            <select
                                                className="form-input"
                                                style={{ minHeight: '36px', padding: '4px 10px', width: 'auto' }}
                                                value={order.status}
                                                disabled={updatingOrder === order.order_number}
                                                onChange={(e) => handleStatusChange(order.order_number, e.target.value)}
                                                aria-label={`Statut de la commande ${order.order_number}`}
                                            >
                                                {ORDER_STATUS_OPTIONS.map((opt) => (
                                                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                                                ))}
                                            </select>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                </div>
            </motion.div>

            {/* Top Products Table */}
            <motion.div
                className="top-products-table"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5 }}
            >
                <h3>Classement des produits par revenus</h3>
                <div className="table-responsive">
                    <table className="admin-table">
                        <thead>
                            <tr>
                                <th>Produit</th>
                                <th>Unités Vendues</th>
                                <th>Total Ventes</th>
                            </tr>
                        </thead>
                        <tbody>
                            {data.top_products.map((item, idx) => (
                                <tr key={idx}>
                                    <td>{item.name}</td>
                                    <td>{item.quantity}</td>
                                    <td>{item.sales.toFixed(2)}$</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </motion.div>
        </div>
    );
}
