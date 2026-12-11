import { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion'; // eslint-disable-line no-unused-vars
import { useCart } from '../context/useCart';
import { useWishlist } from '../context/useWishlist';
import { toast } from 'react-hot-toast';
import '../styles/ProductCard.css';

export default function ProductCard({ product }) {
    const { addToCart } = useCart();
    const { toggleWishlist, isInWishlist } = useWishlist();
    const [imgState, setImgState] = useState('loading');
    const [adding, setAdding] = useState(false);
    const [justAdded, setJustAdded] = useState(false);

    const wishlisted = isInWishlist(product.id);
    const ratingValue = Math.round(product.average_rating || 5);
    const priceNumber = Number(product.price || 0);
    const originalPriceNumber = product.original_price ? Number(product.original_price) : null;

    const handleAddToCart = async (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (adding) return;
        setAdding(true);
        const result = await addToCart(product, 1);
        setAdding(false);
        if (result.success) {
            setJustAdded(true);
            toast.success(`${product.name} ajouté au panier !`);
            setTimeout(() => setJustAdded(false), 1600);
        } else {
            toast.error('Impossible d\'ajouter ce produit au panier.');
        }
    };

    const handleToggleWishlist = (e) => {
        e.preventDefault();
        e.stopPropagation();
        toggleWishlist(product);
    };

    return (
        <motion.article
            className="product-card"
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-40px' }}
            transition={{ duration: 0.35, ease: [0.16, 1, 0.3, 1] }}
        >
            <Link to={`/produit/${product.id}`} className="product-link">
                <div className="product-image-container">
                    {imgState === 'loading' && (
                        <div className="product-image-skeleton shimmer" aria-hidden="true"></div>
                    )}
                    {imgState === 'error' ? (
                        <div className="product-image-fallback">
                            <span>Ness Food</span>
                        </div>
                    ) : (
                        <img
                            src={product.primary_image || product.image_url || product.image || '/favicon.png'}
                            alt={product.name}
                            className={`product-image ${imgState === 'loaded' ? 'visible' : 'hidden'}`}
                            onLoad={() => setImgState('loaded')}
                            onError={() => setImgState('error')}
                            loading="lazy"
                        />
                    )}

                    {/* Top-left badges */}
                    <div className="product-tags-container">
                        {product.discount_percentage > 0 && (
                            <span className="product-pill product-pill-discount">
                                -{product.discount_percentage}%
                            </span>
                        )}
                        {product.tags && product.tags.slice(0, 2).map((tag) => {
                            const safeColor = /^#[0-9a-fA-F]{3,8}$/.test(tag.color || '')
                                ? tag.color
                                : 'var(--color-green)';
                            return (
                                <span
                                    key={tag.id}
                                    className="product-pill"
                                    style={{ backgroundColor: safeColor }}
                                >
                                    {tag.name}
                                </span>
                            );
                        })}
                    </div>

                    {/* Floating Wishlist ("J'adore") button */}
                    <button
                        type="button"
                        className={`wishlist-fab ${wishlisted ? 'active' : ''}`}
                        onClick={handleToggleWishlist}
                        aria-label={wishlisted ? 'Retirer des favoris' : 'Ajouter aux favoris'}
                        aria-pressed={wishlisted}
                        title={wishlisted ? 'Retirer des favoris' : 'J\'adore'}
                    >
                        <svg
                            xmlns="http://www.w3.org/2000/svg"
                            width="18"
                            height="18"
                            viewBox="0 0 24 24"
                            fill={wishlisted ? 'currentColor' : 'none'}
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            aria-hidden="true"
                        >
                            <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
                        </svg>
                    </button>
                </div>

                <div className="product-info">
                    <div className="product-meta-row">
                        <span className="product-category-label">
                            {product.category_name || 'Spécialité'}
                            {product.weight ? ` · ${product.weight}` : ''}
                        </span>
                        <div className="rating" aria-label={`Note ${ratingValue} sur 5`}>
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="var(--ci-orange)" stroke="var(--ci-orange)" strokeWidth="1.5" aria-hidden="true">
                                <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2" />
                            </svg>
                            <span className="rating-count tabular-nums">
                                {product.average_rating ? product.average_rating : 'Nouveau'}
                            </span>
                        </div>
                    </div>

                    <h3 className="product-title">{product.name}</h3>

                    <p className="product-description">
                        {product.short_description || product.description || 'Préparé avec des ingrédients 100 % naturels.'}
                    </p>

                    <div className="product-footer">
                        <div className="product-price-group tabular-nums">
                            <span className="product-price">{priceNumber.toFixed(2)} $CAD</span>
                            {originalPriceNumber && originalPriceNumber > priceNumber && (
                                <span className="product-original-price">
                                    {originalPriceNumber.toFixed(2)} $
                                </span>
                            )}
                        </div>

                        <button
                            type="button"
                            className={`card-add-btn ${justAdded ? 'added' : ''}`}
                            onClick={handleAddToCart}
                            disabled={adding || product.in_stock === false}
                        >
                            {product.in_stock === false ? (
                                'Rupture'
                            ) : justAdded ? (
                                <>
                                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                        <polyline points="20 6 9 17 4 12" />
                                    </svg>
                                    Ajouté
                                </>
                            ) : (
                                <>
                                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                        <line x1="12" y1="5" x2="12" y2="19" />
                                        <line x1="5" y1="12" x2="19" y2="12" />
                                    </svg>
                                    {adding ? '...' : 'Ajouter'}
                                </>
                            )}
                        </button>
                    </div>
                </div>
            </Link>
        </motion.article>
    );
}
