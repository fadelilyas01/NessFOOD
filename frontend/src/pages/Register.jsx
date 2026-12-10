import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/useAuth';
import '../styles/Login.css';

function evaluatePasswordStrength(password) {
    if (!password) return { score: 0, label: '', color: 'var(--color-gray-light)' };
    let score = 0;
    if (password.length >= 8) score += 1;
    if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
    if (/\d/.test(password)) score += 1;
    if (/[^A-Za-z0-9]/.test(password)) score += 1;

    const levels = [
        { label: 'Très faible — utilisez au moins 8 caractères', color: '#dc2626' },
        { label: 'Faible — ajoutez majuscules et chiffres', color: '#ea580c' },
        { label: 'Moyen — ajoutez un caractère spécial', color: '#d97706' },
        { label: 'Bon mot de passe', color: '#65a30d' },
        { label: 'Excellent mot de passe', color: 'var(--color-green)' },
    ];
    return { score, ...levels[score] };
}

export default function Register() {
    const navigate = useNavigate();
    const { register } = useAuth();
    const [formData, setFormData] = useState({
        first_name: '',
        last_name: '',
        email: '',
        password: '',
        password_confirm: '',
        phone: '',
    });
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const passwordStrength = useMemo(
        () => evaluatePasswordStrength(formData.password),
        [formData.password]
    );

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (loading) return;
        setError('');

        if (formData.password !== formData.password_confirm) {
            setError('Les mots de passe ne correspondent pas.');
            return;
        }

        setLoading(true);

        const result = await register({
            ...formData,
            username: formData.email.trim().toLowerCase(),
        });

        if (result.success) {
            navigate('/');
        } else {
            setError(result.error);
        }

        setLoading(false);
    };

    const handleChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value,
        });
    };

    return (
        <main className="auth-page">
            <div className="auth-container">
                <div className="auth-card">
                    <h1>Créer un compte</h1>
                    <p className="auth-subtitle">Rejoignez la communauté Ness Food</p>

                    {error && (
                        <div className="auth-error" role="alert" aria-live="polite">
                            {error}
                        </div>
                    )}

                    <form onSubmit={handleSubmit} className="auth-form">
                        <div className="form-row">
                            <div className="form-group">
                                <label className="form-label" htmlFor="first_name">Prénom *</label>
                                <input
                                    type="text"
                                    id="first_name"
                                    name="first_name"
                                    className="form-input"
                                    value={formData.first_name}
                                    onChange={handleChange}
                                    required
                                    autoComplete="given-name"
                                />
                            </div>
                            <div className="form-group">
                                <label className="form-label" htmlFor="last_name">Nom *</label>
                                <input
                                    type="text"
                                    id="last_name"
                                    name="last_name"
                                    className="form-input"
                                    value={formData.last_name}
                                    onChange={handleChange}
                                    required
                                    autoComplete="family-name"
                                />
                            </div>
                        </div>

                        <div className="form-group">
                            <label className="form-label" htmlFor="email">Email *</label>
                            <input
                                type="email"
                                id="email"
                                name="email"
                                className="form-input"
                                value={formData.email}
                                onChange={handleChange}
                                required
                                autoComplete="email"
                            />
                        </div>

                        <div className="form-group">
                            <label className="form-label" htmlFor="phone">Téléphone</label>
                            <input
                                type="tel"
                                id="phone"
                                name="phone"
                                className="form-input"
                                value={formData.phone}
                                onChange={handleChange}
                                autoComplete="tel"
                            />
                        </div>

                        <div className="form-group">
                            <label className="form-label" htmlFor="password">Mot de passe *</label>
                            <div className="password-input-wrapper">
                                <input
                                    type={showPassword ? 'text' : 'password'}
                                    id="password"
                                    name="password"
                                    className="form-input"
                                    value={formData.password}
                                    onChange={handleChange}
                                    required
                                    minLength={8}
                                    autoComplete="new-password"
                                />
                                <button
                                    type="button"
                                    className="password-toggle-btn"
                                    onClick={() => setShowPassword((prev) => !prev)}
                                    aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                                    aria-pressed={showPassword}
                                >
                                    {showPassword ? 'Masquer' : 'Voir'}
                                </button>
                            </div>
                            {formData.password && (
                                <div className="password-strength" aria-live="polite">
                                    <div className="strength-bar">
                                        <div
                                            className="strength-fill"
                                            style={{
                                                transform: `scaleX(${Math.max(0.15, passwordStrength.score / 4)})`,
                                                backgroundColor: passwordStrength.color,
                                            }}
                                        />
                                    </div>
                                    <span className="strength-label">{passwordStrength.label}</span>
                                </div>
                            )}
                        </div>

                        <div className="form-group">
                            <label className="form-label" htmlFor="password_confirm">Confirmer le mot de passe *</label>
                            <input
                                type={showPassword ? 'text' : 'password'}
                                id="password_confirm"
                                name="password_confirm"
                                className="form-input"
                                value={formData.password_confirm}
                                onChange={handleChange}
                                required
                                autoComplete="new-password"
                            />
                        </div>

                        <button
                            type="submit"
                            className="btn btn-primary btn-lg btn-full"
                            disabled={loading}
                        >
                            {loading ? 'Création du compte...' : 'Créer mon compte'}
                        </button>
                    </form>

                    <div className="auth-footer">
                        <p>Déjà un compte ?</p>
                        <Link to="/connexion" className="auth-link">Se connecter</Link>
                    </div>
                </div>
            </div>
        </main>
    );
}
