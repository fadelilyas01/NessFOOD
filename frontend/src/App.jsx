import { BrowserRouter as Router, Routes, Route, Navigate, Link, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './context/AuthContext';
import { useAuth } from './context/useAuth';
import { CartProvider } from './context/CartContext';
import { ProductsProvider } from './context/ProductsContext';
import { ThemeProvider } from './context/ThemeProvider';
import { WishlistProvider } from './context/WishlistContext';
import Header from './components/Header';
import Footer from './components/Footer';
import ScrollToTop from './components/ScrollToTop';
import Home from './pages/Home';
import Shop from './pages/Shop';
import ProductDetail from './pages/ProductDetail';
import Cart from './pages/Cart';
import Wishlist from './pages/Wishlist';
import Checkout from './pages/Checkout';
import About from './pages/About';
import Contact from './pages/Contact';
import Login from './pages/Login';
import Register from './pages/Register';
import Profile from './pages/Profile';
import OrderHistory from './pages/OrderHistory';
import Loyalty from './pages/Loyalty';
import AdminDashboard from './pages/AdminDashboard';
import PaymentSuccess from './pages/PaymentSuccess';
import PaymentCancel from './pages/PaymentCancel';
import './styles/index.css';

import { FAQ, Shipping, Returns, Legal, Privacy, Terms } from './pages/InfoPages';

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();
  if (loading) {
    return null;
  }
  if (!isAuthenticated) {
    return <Navigate to="/connexion" state={{ from: location }} replace />;
  }
  return children;
}

function NotFound() {
  return (
    <main className="section">
      <div className="container text-center" style={{ maxWidth: '520px' }}>
        <h1>404</h1>
        <p className="text-gray" style={{ marginTop: 'var(--space-4)', marginBottom: 'var(--space-6)' }}>
          La page que vous recherchez est introuvable ou a été déplacée.
        </p>
        <div style={{ display: 'flex', gap: 'var(--space-3)', justifyContent: 'center', flexWrap: 'wrap' }}>
          <Link to="/" className="btn btn-primary">Retour à l&apos;accueil</Link>
          <Link to="/boutique" className="btn btn-secondary">Voir la boutique</Link>
        </div>
      </div>
    </main>
  );
}

function AdminRoute({ children }) {
  const { user, isAuthenticated, loading } = useAuth();
  if (loading) {
    return null;
  }
  if (!isAuthenticated) {
    return <Navigate to="/connexion" replace />;
  }
  if (user?.role !== 'admin' && !user?.is_staff) {
    return <Navigate to="/" replace />;
  }
  return children;
}

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <ProductsProvider>
          <WishlistProvider>
            <CartProvider>
              <Router>
                <ScrollToTop />
                <Toaster
                  position="bottom-right"
                  toastOptions={{
                    duration: 4000,
                    style: {
                      background: 'var(--color-black)',
                      color: 'var(--color-white)',
                      boxShadow: 'var(--shadow-lg)',
                      borderRadius: 'var(--radius-lg)',
                      padding: '16px',
                    },
                    success: {
                      iconTheme: {
                        primary: 'var(--color-green)',
                        secondary: 'var(--color-white)',
                      },
                    },
                  }}
                />
                <div className="app">
                  <a href="#main-content" className="skip-link">
                    Aller au contenu principal
                  </a>
                  <Header />
                  <div id="main-content" tabIndex={-1}>
                  <Routes>
                    <Route path="/" element={<Home />} />
                    <Route path="/boutique" element={<Shop />} />
                    <Route path="/produit/:id" element={<ProductDetail />} />
                    <Route path="/panier" element={<Cart />} />
                    <Route path="/favoris" element={<Wishlist />} />
                    <Route path="/paiement" element={<ProtectedRoute><Checkout /></ProtectedRoute>} />
                    <Route path="/paiement/succes" element={<ProtectedRoute><PaymentSuccess /></ProtectedRoute>} />
                    <Route path="/paiement/annule" element={<PaymentCancel />} />
                    <Route path="/a-propos" element={<About />} />
                    <Route path="/contact" element={<Contact />} />
                    <Route path="/connexion" element={<Login />} />
                    <Route path="/inscription" element={<Register />} />
                    <Route path="/profil" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
                    <Route path="/commandes" element={<ProtectedRoute><OrderHistory /></ProtectedRoute>} />
                    <Route path="/fidelite" element={<ProtectedRoute><Loyalty /></ProtectedRoute>} />
                    <Route path="/admin/dashboard" element={<AdminRoute><AdminDashboard /></AdminRoute>} />

                    {/* Info Pages */}
                    <Route path="/faq" element={<FAQ />} />
                    <Route path="/livraison" element={<Shipping />} />
                    <Route path="/retours" element={<Returns />} />
                    <Route path="/mentions-legales" element={<Legal />} />
                    <Route path="/confidentialite" element={<Privacy />} />
                    <Route path="/cgv" element={<Terms />} />
                    <Route path="*" element={<NotFound />} />
                  </Routes>
                  </div>
                  <Footer />
                </div>
              </Router>
            </CartProvider>
          </WishlistProvider>
        </ProductsProvider>
      </AuthProvider>
    </ThemeProvider>
  );
}


export default App;
