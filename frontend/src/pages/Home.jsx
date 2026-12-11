import { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion'; // eslint-disable-line no-unused-vars
import ProductCard from '../components/ProductCard';
import SkeletonLoader from '../components/SkeletonLoader';
import { useProductsQuery, useCategoriesQuery } from '../hooks/useProductsQuery';
import { subscribeNewsletter } from '../services/newsletter.service';
import { toast } from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import '../styles/Home.css';

// Animation variants
const fadeInUp = {
    hidden: { opacity: 0, y: 30 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.6 } }
};

const staggerContainer = {
    hidden: { opacity: 0 },
    visible: {
        opacity: 1,
        transition: {
            staggerChildren: 0.2
        }
    }
};

export default function Home() {
    const { t } = useTranslation();
    const [currentSlide, setCurrentSlide] = useState(0);
    const [email, setEmail] = useState('');
    const [submitting, setSubmitting] = useState(false);

    const { data: featuredData, isLoading: isFeaturedLoading } = useProductsQuery({ is_featured: true });
    const { data: heroData, isLoading: isHeroLoading } = useProductsQuery({ is_hero_slider: true });
    const { data: categoriesData } = useCategoriesQuery();

    const isLoading = isFeaturedLoading || isHeroLoading;
    const featuredProducts = useMemo(
        () => (Array.isArray(featuredData) ? featuredData : featuredData?.results || []),
        [featuredData]
    );
    const categories = useMemo(
        () => (Array.isArray(categoriesData) ? categoriesData : categoriesData?.results || []),
        [categoriesData]
    );

    // Select specific products for the hero slider
    // If not found, fallback to first 3 featured products
    const heroProducts = useMemo(() => {
        let hero = heroData?.results || [];
        if (hero.length === 0 && featuredProducts.length > 0) {
            hero = featuredProducts.slice(0, 3);
        }
        return hero;
    }, [heroData, featuredProducts]);

    // Auto-scroll slider logic (Netflix style 5s)
    useEffect(() => {
        if (heroProducts.length === 0) return;

        const interval = setInterval(() => {
            setCurrentSlide((prev) => (prev + 1) % heroProducts.length);
        }, 5000); // 5 seconds

        return () => clearInterval(interval);
    }, [heroProducts]);

    const handleSubscribe = async (e) => {
        e.preventDefault();
        if (!email) return;
        setSubmitting(true);
        try {
            await subscribeNewsletter(email);
            toast.success('Merci pour votre inscription ! À bientôt dans votre boîte mail.');
            setEmail('');
        } catch (error) {
            toast.error(error.message || 'Une erreur est survenue lors de l\'inscription.');
        } finally {
            setSubmitting(false);
        }
    };

    if (isLoading) {
        return (
            <main className="home">
                <section className="hero-slider" style={{ backgroundColor: 'var(--color-beige)' }}>
                    <div className="container" style={{ display: 'flex', height: '100%', alignItems: 'center', padding: '5%' }}>
                        <div style={{ width: '50%' }}>
                            <div style={{ width: '80px', marginBottom: '1rem' }}><SkeletonLoader type="badge" count={1} /></div>
                            <SkeletonLoader type="title" count={1} />
                            <div style={{ marginTop: '1rem', marginBottom: '2rem' }}><SkeletonLoader type="text" count={3} /></div>
                            <div style={{ display: 'flex', gap: '1rem' }}>
                                <div style={{ width: '180px' }}><SkeletonLoader type="btn" count={1} /></div>
                                <div style={{ width: '180px' }}><SkeletonLoader type="btn" count={1} /></div>
                            </div>
                        </div>
                    </div>
                </section>
                <section className="featured section bg-white">
                    <div className="container">
                        <div className="products-grid">
                            <SkeletonLoader type="card" count={4} />
                        </div>
                    </div>
                </section>
            </main>
        );
    }

    // Default static hero if no products found (Fallback)
    if (heroProducts.length === 0) {
        return (
            <main className="home">
                <section className="hero-fallback">
                    <div className="hero-overlay"></div>
                    <div className="container" style={{ position: 'relative', zIndex: 2 }}>
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.8 }}
                            className="hero-content text-center"
                        >
                            <h1 className="hero-title-large">L'Excellence du Goût Ivoirien</h1>
                            <p className="hero-subtitle">Découvrez le Plakalidrom et nos spécialités faites maison, livrées chez vous.</p>
                            <div style={{ marginTop: '2rem' }}>
                                <Link to="/boutique" className="btn btn-primary btn-lg">
                                    Voir la carte
                                </Link>
                            </div>
                        </motion.div>
                    </div>
                </section>
            </main>
        );
    }

    return (
        <main className="home">
            {/* Hero Slider Section (Netflix Style) */}
            <section className="hero-slider">
                {heroProducts.map((product, index) => {
                    const rawImg = product.primary_image || product.image || '';
                    const allowedProtocol = import.meta.env.DEV
                        ? /^(https?:\/\/|\/(?!\/))/
                        : /^(https:\/\/|\/(?!\/))/;
                    const isSafeImg =
                        typeof rawImg === 'string' &&
                        allowedProtocol.test(rawImg) &&
                        !/['"()\\\r\n]/.test(rawImg);
                    const safeBgUrl = isSafeImg ? rawImg : '/favicon.png';
                    return (
                    <div
                        key={product.id}
                        className={`slide ${index === currentSlide ? 'active' : ''}`}
                        style={{ backgroundImage: `url("${safeBgUrl}")` }}
                    >
                        <div className="container">
                            <motion.div
                                className="slide-content"
                                initial="hidden"
                                animate={index === currentSlide ? "visible" : "hidden"}
                                variants={staggerContainer}
                            >
                                <motion.span className="slide-badge" variants={fadeInUp}>
                                    Nouveau
                                </motion.span>
                                <motion.h1 className="slide-title" variants={fadeInUp}>
                                    {product.name}
                                </motion.h1>
                                <motion.p className="slide-description" variants={fadeInUp}>
                                    {product.description?.substring(0, 150)}...
                                </motion.p>
                                <motion.div className="slide-buttons" variants={fadeInUp}>
                                    <Link to={`/produit/${product.id}`} className="btn btn-primary btn-lg tabular-nums">
                                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                            <path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z" />
                                            <line x1="3" y1="6" x2="21" y2="6" />
                                            <path d="M16 10a4 4 0 0 1-8 0" />
                                        </svg>
                                        {t('home.order_item')} • {product.price} $CAD
                                    </Link>
                                    <Link to="/boutique" className="btn btn-secondary btn-lg">
                                        {t('home.see_menu')}
                                    </Link>
                                </motion.div>
                            </motion.div>
                        </div>
                    </div>
                    );
                })}

                {/* Progress Bar for Countdown */}
                <div className="progress-bar-container">
                    {heroProducts.map((_, index) => (
                        index === currentSlide && <div key={index} className="progress-bar"></div>
                    ))}
                </div>

                {/* Dots Navigation */}
                <div className="slider-dots">
                    {heroProducts.map((_, index) => (
                        <div
                            key={index}
                            className={`dot ${index === currentSlide ? 'active' : ''}`}
                            onClick={() => setCurrentSlide(index)}
                        ></div>
                    ))}
                </div>
            </section>

            {/* Benefits Section */}
            <section className="benefits section">
                <div className="container">
                    <motion.div
                        className="benefits-grid"
                        initial="hidden"
                        whileInView="visible"
                        viewport={{ once: true, margin: "-100px" }}
                        variants={staggerContainer}
                    >
                        <BenefitCard
                            icon={
                                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                    <circle cx="12" cy="12" r="10" />
                                    <polyline points="12 6 12 12 16 14" />
                                </svg>
                            }
                            title={t('home.benefits.ready_title')}
                            desc={t('home.benefits.ready_desc')}
                        />
                        <BenefitCard
                            icon={
                                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                    <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />
                                    <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />
                                </svg>
                            }
                            title={t('home.benefits.natural_title')}
                            desc={t('home.benefits.natural_desc')}
                        />
                        <BenefitCard
                            icon={
                                <svg width="32" height="22" viewBox="0 0 36 24" aria-label="Drapeau de la Côte d'Ivoire" style={{ borderRadius: '3px', boxShadow: '0 1px 4px rgba(0,0,0,0.18)' }}>
                                    <rect x="0" y="0" width="12" height="24" fill="#F77F00" />
                                    <rect x="12" y="0" width="12" height="24" fill="#FFFFFF" />
                                    <rect x="24" y="0" width="12" height="24" fill="#009E60" />
                                </svg>
                            }
                            title={t('home.benefits.authentic_title')}
                            desc={t('home.benefits.authentic_desc')}
                        />
                        <BenefitCard
                            icon={
                                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
                                </svg>
                            }
                            title={t('home.benefits.love_title')}
                            desc={t('home.benefits.love_desc')}
                        />
                    </motion.div>
                </div>
            </section>

            {/* Categories Section */}
            <section className="categories-section section bg-white">
                <div className="container">
                    <motion.div
                        className="section-title"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2>{t('home.categories_title')}</h2>
                        <p>{t('home.categories_subtitle')}</p>
                    </motion.div>

                    <div className="categories-grid">
                        {categories.map((cat, idx) => (
                            <Link to={`/boutique?category=${cat.id}`} key={cat.id} className="category-card-link">
                                <motion.div
                                    className="category-card"
                                    initial={{ opacity: 0, scale: 0.9 }}
                                    whileInView={{ opacity: 1, scale: 1 }}
                                    viewport={{ once: true }}
                                    transition={{ delay: idx * 0.1 }}
                                    whileHover={{ y: -5 }}
                                >
                                    <div className="category-icon-wrapper">
                                        <img src={cat.image || `https://images.unsplash.com/photo-1547592180-85f173990554?w=200&h=200&fit=crop`} alt={cat.name} />
                                    </div>
                                    <h3>{cat.name}</h3>
                                </motion.div>
                            </Link>
                        ))}
                    </div>
                </div>
            </section>

            {/* Featured Products Section */}
            <section className="featured section bg-white">
                <div className="container">
                    <motion.div
                        className="section-title"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2>{t('home.featured_title')}</h2>
                        <p>{t('home.featured_subtitle', 'Découvrez notre sélection de spécialités authentiques')}</p>
                    </motion.div>

                    <div className="products-grid">
                        {featuredProducts.map(product => (
                            <ProductCard key={product.id} product={product} />
                        ))}
                    </div>

                    <div className="text-center" style={{ marginTop: 'var(--space-10)' }}>
                        <Link to="/boutique" className="btn btn-secondary btn-lg">
                            Voir tous les produits
                        </Link>
                    </div>
                </div>
            </section>

            {/* About Section */}
            <section className="about-section section bg-beige">
                <div className="container">
                    <div className="about-grid">
                        <motion.div
                            className="about-image"
                            initial={{ opacity: 0, x: -50 }}
                            whileInView={{ opacity: 1, x: 0 }}
                            viewport={{ once: true }}
                        >
                            <img src="https://images.unsplash.com/photo-1547592180-85f173990554?q=80&w=1200" alt="Notre cuisine" />
                            <div className="experience-badge" style={{ display: 'inline-flex', alignItems: 'center', gap: '8px' }}>
                                <svg width="21" height="14" viewBox="0 0 36 24" aria-hidden="true" style={{ borderRadius: '2px', flexShrink: 0 }}>
                                    <rect x="0" y="0" width="12" height="24" fill="#F77F00" />
                                    <rect x="12" y="0" width="12" height="24" fill="#FFFFFF" />
                                    <rect x="24" y="0" width="12" height="24" fill="#009E60" />
                                </svg>
                                <span>{t('home.about.heritage_badge')}</span>
                            </div>
                        </motion.div>
                        <motion.div
                            className="about-info"
                            initial={{ opacity: 0, x: 50 }}
                            whileInView={{ opacity: 1, x: 0 }}
                            viewport={{ once: true }}
                        >
                            <span className="section-subtitle">{t('home.about.subtitle')}</span>
                            <h2>{t('home.about.heading')}</h2>
                            <p>{t('home.about.text1')}</p>
                            <p>{t('home.about.text2')}</p>
                            <div className="about-features">
                                <div className="feature"><span className="check">✓</span> {t('home.about.feature1')}</div>
                                <div className="feature"><span className="check">✓</span> {t('home.about.feature2')}</div>
                                <div className="feature"><span className="check">✓</span> {t('home.about.feature3')}</div>
                            </div>
                            <Link to="/a-propos" className="btn btn-primary">{t('home.about.cta')}</Link>
                        </motion.div>
                    </div>
                </div>
            </section>

            {/* How It Works Section */}
            <section className="how-it-works section">
                <div className="container">
                    <motion.div
                        className="section-title"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2>{t('home.how_it_works.title')}</h2>
                        <p>{t('home.how_it_works.subtitle')}</p>
                    </motion.div>
                    <div className="steps-grid">
                        <StepCard number="1" title={t('home.how_it_works.step1_title')} desc={t('home.how_it_works.step1_desc')} />
                        <div className="step-arrow">→</div>
                        <StepCard number="2" title={t('home.how_it_works.step2_title')} desc={t('home.how_it_works.step2_desc')} />
                        <div className="step-arrow">→</div>
                        <StepCard number="3" title={t('home.how_it_works.step3_title')} desc={t('home.how_it_works.step3_desc')} />
                    </div>
                </div>
            </section>

            {/* Newsletter Section */}
            <section className="home-newsletter section">
                <div className="container">
                    <motion.div
                        className="newsletter-card"
                        initial={{ opacity: 0, scale: 0.95 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        viewport={{ once: true }}
                    >
                        <div className="newsletter-content">
                            <h3>{t('home.newsletter_title')}</h3>
                            <p>{t('home.newsletter_subtitle')}</p>
                            <form className="newsletter-form" onSubmit={handleSubscribe}>
                                <input
                                    type="email"
                                    placeholder="Votre adresse email"
                                    required
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    disabled={submitting}
                                />
                                <button type="submit" className="btn btn-primary" disabled={submitting}>
                                    {submitting ? 'Inscription...' : 'S\'inscrire'}
                                </button>
                            </form>
                            <p className="privacy-text">*Nous respectons votre vie privée. Désinscription possible à tout moment.</p>
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* Testimonials Section */}
            <section className="testimonials section bg-white">
                <div className="container">
                    <motion.div
                        className="section-title"
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        viewport={{ once: true }}
                    >
                        <h2>{t('home.testimonials.title')}</h2>
                        <p>{t('home.testimonials.subtitle')}</p>
                    </motion.div>

                    <div className="testimonials-grid">
                        <TestimonialCard
                            name="Marie K."
                            text="Le meilleur Plakali que j'ai mangé depuis mon retour de Babi ! La sauce est incroyable."
                            stars={5}
                        />
                        <TestimonialCard
                            name="Jean-Marc D."
                            text="Livraison rapide et emballage soigné. On sent que c'est fait maison avec amour."
                            stars={5}
                        />
                        <TestimonialCard
                            name="Sophie L."
                            text="Une découverte fantastique. Je commande maintenant toutes les semaines pour mes déjeuners."
                            stars={4}
                        />
                    </div>
                </div>
            </section>

            {/* CTA Section */}
            <section className="cta-section">
                <div className="container">
                    <motion.div
                        className="cta-content"
                        initial={{ opacity: 0, scale: 0.9 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        viewport={{ once: true }}
                    >
                        <h2>{t('home.cta.title')}</h2>
                        <p>{t('home.cta.subtitle')}</p>
                        <Link to="/boutique" className="btn btn-primary btn-lg">
                            {t('home.cta.button')}
                            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                <line x1="5" y1="12" x2="19" y2="12"></line>
                                <polyline points="12 5 19 12 12 19"></polyline>
                            </svg>
                        </Link>
                    </motion.div>
                </div>
            </section>
        </main>
    );
}

// Helper Components
function BenefitCard({ icon, title, desc }) {
    return (
        <motion.div
            className="benefit-card"
            variants={fadeInUp}
            whileHover={{ y: -10 }}
        >
            <div className="benefit-icon">{icon}</div>
            <h3>{title}</h3>
            <p>{desc}</p>
        </motion.div>
    );
}

function StepCard({ number, title, desc }) {
    return (
        <motion.div
            className="step-card"
            initial={{ opacity: 0, x: -20 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            whileHover={{ scale: 1.05 }}
        >
            <div className="step-number">{number}</div>
            <h3>{title}</h3>
            <p>{desc}</p>
        </motion.div>
    );
}

function TestimonialCard({ name, text, stars }) {
    return (
        <motion.div
            className="testimonial-card"
            whileHover={{ y: -5 }}
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
        >
            <div className="testimonial-stars">{'★'.repeat(stars)}</div>
            <p className="testimonial-text">"{text}"</p>
            <div className="testimonial-author">
                <div className="author-avatar">{name.charAt(0)}</div>
                <span style={{ fontWeight: 600, color: 'var(--color-brown)' }}>{name}</span>
            </div>
        </motion.div>
    );
}
