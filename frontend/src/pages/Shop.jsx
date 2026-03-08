import { useState } from 'react';
import ProductCard from '../components/ProductCard';
import SkeletonLoader from '../components/SkeletonLoader';
import { useProductsQuery, useCategoriesQuery } from '../hooks/useProductsQuery';
import { useTranslation } from 'react-i18next';
import '../styles/Shop.css';

export default function Shop() {
    const { t } = useTranslation();
    const [filter, setFilter] = useState('all');
    const [dietaryFilter, setDietaryFilter] = useState('all');
    const [sortBy, setSortBy] = useState('featured');

    const { data: productsData, isLoading: isProductsLoading } = useProductsQuery();
    const { data: categoriesData } = useCategoriesQuery();

    const products = productsData?.results || productsData || [];
    const fetchedCategories = categoriesData?.results || categoriesData || [];

    const categories = [
        { id: 'all', name: t('shop.filter_all') },
        ...fetchedCategories.map(c => ({ id: c.slug, name: c.name }))
    ];

    const filteredProducts = products
        .filter(product => {
            const categoryMatch = filter === 'all' || product.category?.slug === filter || product.category === filter;
            const dietaryMatch = dietaryFilter === 'all' ||
                product.tags?.some(tag => tag.name.toLowerCase() === dietaryFilter.toLowerCase()) ||
                product.tags?.includes(dietaryFilter);
            return categoryMatch && dietaryMatch;
        })
        .sort((a, b) => {
            switch (sortBy) {
                case 'price-asc':
                    return a.price - b.price;
                case 'price-desc':
                    return b.price - a.price;
                case 'name':
                    return a.name.localeCompare(b.name);
                default: // featured
                    return (b.is_featured ? 1 : 0) - (a.is_featured ? 1 : 0);
            }
        });

    if (isProductsLoading) {
        return (
            <main className="shop-page">
                <section className="shop-hero" style={{ backgroundColor: 'var(--color-beige-dark)' }}>
                    <div className="container" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                        <div style={{ width: '40%' }}><SkeletonLoader type="title" count={1} /></div>
                        <div style={{ marginTop: '1rem', width: '60%' }}>
                            <SkeletonLoader type="text" count={1} />
                        </div>
                    </div>
                </section>
                <section className="shop-content section">
                    <div className="container">
                        <div className="shop-products-grid">
                            <SkeletonLoader type="card" count={6} />
                        </div>
                    </div>
                </section>
            </main>
        );
    }

    return (
        <main className="shop-page">
            {/* Hero Banner */}
            <section className="shop-hero">
                <div className="container">
                    <h1>{t('shop.title')}</h1>
                    <p>{t('shop.subtitle')}</p>
                </div>
            </section>

            {/* Shop Content */}
            <section className="shop-content section">
                <div className="container">
                    {/* Filters */}
                    <div className="shop-filters">
                        <div className="filter-categories">
                            {categories.map(cat => (
                                <button
                                    key={cat.id}
                                    className={`filter-btn ${filter === cat.id ? 'active' : ''}`}
                                    onClick={() => setFilter(cat.id)}
                                >
                                    {cat.name}
                                </button>
                            ))}
                        </div>

                        {/* Dietary Filters */}
                        <div className="filter-dietary" style={{ marginTop: '1rem', display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                            {['all', 'Végétarien', 'Épicé', 'Halal'].map(diet => (
                                <button
                                    key={diet}
                                    className={`filter-btn-sm ${dietaryFilter === diet ? 'active' : ''}`}
                                    onClick={() => setDietaryFilter(diet)}
                                    // ... inline styles ...
                                    style={{
                                        padding: '5px 15px',
                                        borderRadius: '20px',
                                        border: '1px solid var(--color-border)',
                                        backgroundColor: dietaryFilter === diet ? 'var(--color-primary)' : 'transparent',
                                        color: dietaryFilter === diet ? 'white' : 'var(--color-text)',
                                        fontSize: '0.85rem',
                                        cursor: 'pointer',
                                        transition: 'all 0.3s ease'
                                    }}
                                >
                                    {diet === 'all' ? t('shop.dietary_all') : t(`shop.dietary_${diet.toLowerCase()}` || diet)}
                                </button>
                            ))}
                        </div>

                        <div className="filter-sort">
                            <label htmlFor="sort">{t('shop.sort_label')}</label>
                            <select
                                id="sort"
                                value={sortBy}
                                onChange={(e) => setSortBy(e.target.value)}
                                className="sort-select"
                            >
                                <option value="featured">{t('shop.sort_featured')}</option>
                                <option value="price-asc">{t('shop.sort_price_asc')}</option>
                                <option value="price-desc">{t('shop.sort_price_desc')}</option>
                                <option value="name">{t('shop.sort_name')}</option>
                            </select>
                        </div>
                    </div>

                    {/* Products Grid */}
                    <div className="shop-products-grid">
                        {filteredProducts.map(product => (
                            <ProductCard key={product.id} product={product} />
                        ))}
                    </div>

                    {filteredProducts.length === 0 && (
                        <div className="no-products">
                            <p>{t('shop.no_products')}</p>
                        </div>
                    )}
                </div>
            </section>

            {/* Info Banner */}
            <section className="shop-info">
                <div className="container">
                    <div className="info-grid">
                        <div className="info-item">
                            <span className="info-icon">🚚</span>
                            <div>
                                <strong>{t('shop.info.shipping_title')}</strong>
                                <p>{t('shop.info.shipping_desc')}</p>
                            </div>
                        </div>
                        <div className="info-item">
                            <span className="info-icon">🔒</span>
                            <div>
                                <strong>{t('shop.info.payment_title')}</strong>
                                <p>{t('shop.info.payment_desc')}</p>
                            </div>
                        </div>
                        <div className="info-item">
                            <span className="info-icon">📞</span>
                            <div>
                                <strong>{t('shop.info.service_title')}</strong>
                                <p>{t('shop.info.service_desc')}</p>
                            </div>
                        </div>
                        <div className="info-item">
                            <span className="info-icon">✨</span>
                            <div>
                                <strong>{t('shop.info.quality_title')}</strong>
                                <p>{t('shop.info.quality_desc')}</p>
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </main>
    );
}
