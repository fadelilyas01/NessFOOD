import { useRef, useState } from 'react';
import { motion } from 'framer-motion'; // eslint-disable-line no-unused-vars
import { toast } from 'react-hot-toast';
import { useAuth } from '../context/useAuth';
import * as userService from '../services/users.service';
import '../styles/Loyalty.css';

export default function Loyalty() {
    const { user, refreshProfile } = useAuth();
    const [loading, setLoading] = useState(false);
    const [lastCoupon, setLastCoupon] = useState(null);
    const [copied, setCopied] = useState(false);
    const isRedeemingRef = useRef(false);

    const points = user?.loyalty_profile?.points || 0;
    const totalEarned = user?.loyalty_profile?.total_points_earned || 0;
    const progressRatio = Math.min(points / 100, 1);
    const canRedeem = points >= 100;

    const handleRedeem = async () => {
        if (!canRedeem || isRedeemingRef.current) return;
        isRedeemingRef.current = true;
        setLoading(true);
        try {
            const data = await userService.redeemLoyaltyPoints();
            toast.success(data.message);
            setLastCoupon({
                code: data.coupon_code,
                discount: data.discount
            });
            setCopied(false);
            await refreshProfile();
        } catch (error) {
            toast.error(error.response?.data?.error || 'Impossible de convertir vos points pour le moment.');
        } finally {
            isRedeemingRef.current = false;
            setLoading(false);
        }
    };

    const handleCopyCode = async () => {
        if (!lastCoupon?.code) return;
        try {
            await navigator.clipboard.writeText(lastCoupon.code);
            setCopied(true);
            toast.success('Code promo copié !');
            setTimeout(() => setCopied(false), 2500);
        } catch {
            toast.error('Impossible de copier automatiquement. Sélectionnez le code manuellement.');
        }
    };

    return (
        <div className="loyalty-page container section">
            <motion.div
                className="loyalty-header"
                initial={{ opacity: 0, y: -20 }}
                animate={{ opacity: 1, y: 0 }}
            >
                <h1>Mon Programme de Fidélité</h1>
                <p>Cumulez des points à chaque commande et échangez-les contre des réductions exclusives.</p>
            </motion.div>

            <div className="loyalty-grid">
                <motion.div
                    className="loyalty-card balance-card"
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.1 }}
                >
                    <h2>Solde Actuel</h2>
                    <div className="points-display tabular-nums">
                        <span className="points-number">{points}</span>
                        <span className="points-label">pts</span>
                    </div>

                    <div className="progress-container">
                        <div className="progress-bar-bg">
                            <motion.div
                                className="progress-bar-fill"
                                style={{ width: '100%', transformOrigin: 'left center' }}
                                initial={{ scaleX: 0 }}
                                animate={{ scaleX: progressRatio }}
                                transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                            ></motion.div>
                        </div>
                        <p className="progress-text">
                            {canRedeem
                                ? "Félicitations ! Vous pouvez générer un coupon."
                                : `Encore ${100 - points} points pour un coupon de 10 $.`
                            }
                        </p>
                    </div>

                    <button
                        type="button"
                        className="btn btn-primary redeem-btn"
                        disabled={!canRedeem || loading}
                        onClick={handleRedeem}
                    >
                        {loading ? 'Conversion sécurisée...' : 'Convertir 100 pts en 10 $'}
                    </button>

                    {lastCoupon && (
                        <motion.div
                            className="coupon-success"
                            initial={{ opacity: 0, y: 8 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
                        >
                            <h3>Votre coupon est prêt !</h3>
                            <div className="coupon-code-box" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 'var(--space-3)' }}>
                                <code>{lastCoupon.code}</code>
                                <button
                                    type="button"
                                    className="btn btn-secondary btn-sm"
                                    onClick={handleCopyCode}
                                >
                                    {copied ? 'Copié' : 'Copier'}
                                </button>
                            </div>
                            <p>Utilisez ce code lors de votre prochaine commande pour obtenir <strong>{lastCoupon.discount} $</strong> de réduction.</p>
                        </motion.div>
                    )}
                </motion.div>

                <motion.div
                    className="loyalty-card info-card"
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: 0.2 }}
                >
                    <h2>Comment ça marche ?</h2>
                    <ul className="loyalty-steps">
                        <li>
                            <div className="step-icon" aria-hidden="true">
                                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--color-orange)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z" />
                                    <line x1="3" y1="6" x2="21" y2="6" />
                                    <path d="M16 10a4 4 0 0 1-8 0" />
                                </svg>
                            </div>
                            <div>
                                <strong>Commandez vos plats préférés</strong>
                                <p>Gagnez 1 point pour chaque dollar dépensé (hors taxes/livraison).</p>
                            </div>
                        </li>
                        <li>
                            <div className="step-icon" aria-hidden="true">
                                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--color-orange)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
                                </svg>
                            </div>
                            <div>
                                <strong>Cumulez 100 points</strong>
                                <p>Vos points s&apos;affichent automatiquement sur votre tableau de bord.</p>
                            </div>
                        </li>
                        <li>
                            <div className="step-icon" aria-hidden="true">
                                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--color-orange)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <polyline points="20 12 20 22 4 22 4 12" />
                                    <rect x="2" y="7" width="20" height="5" />
                                    <line x1="12" y1="22" x2="12" y2="7" />
                                    <path d="M12 7H7.5a2.5 2.5 0 0 1 0-5C11 2 12 7 12 7z" />
                                    <path d="M12 7h4.5a2.5 2.5 0 0 0 0-5C13 2 12 7 12 7z" />
                                </svg>
                            </div>
                            <div>
                                <strong>Profitez d'une réduction</strong>
                                <p>Générez un code promo de 10$ utilisable quand vous le souhaitez.</p>
                            </div>
                        </li>
                    </ul>

                    <div className="loyalty-stats">
                        <p>Total cumulé Historique : <strong>{totalEarned} pts</strong></p>
                    </div>
                </motion.div>
            </div>
        </div>
    );
}
