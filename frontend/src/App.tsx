import { useState, useEffect } from 'react';
import { BrutalistNavbar, type ActivePage } from './components/layout/BrutalistNavbar';
import { LoginModal } from './components/layout/LoginModal';
import CitizenPortal from './pages/CitizenPortal';
import OfficerDashboard from './pages/OfficerDashboard';
import IntelligenceExplorerPage from './pages/IntelligenceExplorerPage';
import HealthMonitor from './pages/HealthMonitor';
import TechAdminPortal from './pages/TechAdminPortal';
import { api, type UserRole } from './api/api';

const ROLE_PERMISSIONS: Record<UserRole, ActivePage[]> = {
  CITIZEN: ['citizen'],
  OFFICER: ['officer', 'intelligence'],
  ADMIN: ['admin', 'health'],
  EVALUATOR: ['admin', 'health'],
};

const DEFAULT_PAGE: Record<UserRole, ActivePage> = {
  CITIZEN: 'citizen',
  OFFICER: 'officer',
  ADMIN: 'admin',
  EVALUATOR: 'admin',
};

const PORTAL_PATHS: Record<UserRole, string> = {
  CITIZEN: '/citizen',
  OFFICER: '/department',
  ADMIN: '/admin',
  EVALUATOR: '/admin',
};

const PAGE_FROM_PATH: Record<string, ActivePage> = {
  '/citizen': 'citizen',
  '/department': 'officer',
  '/admin': 'admin',
  '/officer': 'officer',
  '/intelligence': 'intelligence',
  '/health': 'health',
};

const PATH_FROM_PAGE: Record<ActivePage, string> = {
  citizen: '/citizen',
  admin: '/admin',
  officer: '/department',
  intelligence: '/intelligence',
  health: '/health',
};

function App() {
  const [initialSession] = useState(() => api.getSession());
  const [currentPage, setCurrentPage] = useState<ActivePage>(() => {
    if (!initialSession) return 'citizen';
    const requestedPage = PAGE_FROM_PATH[window.location.pathname];
    return requestedPage && ROLE_PERMISSIONS[initialSession.role].includes(requestedPage)
      ? requestedPage
      : DEFAULT_PAGE[initialSession.role];
  });
  const [userRole, setUserRole] = useState<UserRole>(() => initialSession?.role || 'CITIZEN');
  const [username, setUsername] = useState(() => initialSession?.username || '');
  const [isAuthenticated, setIsAuthenticated] = useState(() => Boolean(initialSession));
  // Default is Evaluator Mode OFF -> STRICT RBAC BY DEFAULT
  const [isEvaluatorMode] = useState(false);
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [authMessage, setAuthMessage] = useState<string | null>(null);

  useEffect(() => {
    const handleAuthExpired = () => {
      setIsAuthenticated(false);
      setUserRole('CITIZEN');
      setUsername('');
      setCurrentPage('citizen');
      window.history.replaceState({}, '', '/');
      setAuthMessage('Your session has expired or is not authorized. Please log in again.');
      setIsLoginModalOpen(true);
    };
    window.addEventListener('nagardrishti:auth-expired', handleAuthExpired);
    return () => window.removeEventListener('nagardrishti:auth-expired', handleAuthExpired);
  }, []);

  useEffect(() => {
    const handlePopState = () => {
      const page = PAGE_FROM_PATH[window.location.pathname];
      if (page && ROLE_PERMISSIONS[userRole].includes(page)) setCurrentPage(page);
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, [userRole]);

  useEffect(() => {
    if (isAuthenticated && PAGE_FROM_PATH[window.location.pathname] !== currentPage) {
      window.history.replaceState({}, '', PATH_FROM_PAGE[currentPage]);
    }
  }, [currentPage, isAuthenticated]);

  const handleLoginSuccess = (role: UserRole, name: string) => {
    setIsAuthenticated(true);
    setUserRole(role);
    setUsername(name);
    const portalPath = PORTAL_PATHS[role];
    setCurrentPage(DEFAULT_PAGE[role] || ROLE_PERMISSIONS[role][0]);
    window.history.pushState({}, '', portalPath);
  };

  const handlePageChange = (page: ActivePage) => {
    setCurrentPage(page);
    window.history.pushState({}, '', PATH_FROM_PAGE[page]);
  };

  if (!isAuthenticated) {
    return (
      <div className="app-viewport">
        {authMessage && <div className="banner" role="alert" style={{ position: 'fixed', top: '1rem', left: '1rem', right: '1rem', zIndex: 2 }}><span>{authMessage}</span></div>}
        <LoginModal isOpen onClose={() => undefined} onLoginSuccess={handleLoginSuccess} />
      </div>
    );
  }

  return (
    <div className="app-viewport">
      {/* Neo-Brutalist Navbar */}
      <BrutalistNavbar
        currentPage={currentPage}
        onPageChange={handlePageChange}
        userRole={userRole}
        username={username}
        isAuthenticated={isAuthenticated}
        isEvaluatorMode={isEvaluatorMode}
        onOpenLoginModal={() => setIsLoginModalOpen(true)}
      />

      {/* Main Workspace Area */}
      <main className="main-workspace">
        {authMessage && (
          <div className="banner" role="alert" style={{ marginBottom: '1rem' }}>
            <span>{authMessage}</span>
            <button className="btn btn-secondary" onClick={() => setAuthMessage(null)}>Dismiss</button>
          </div>
        )}
        {currentPage === 'citizen' && <CitizenPortal />}
        {currentPage === 'admin' && <TechAdminPortal />}
        {currentPage === 'officer' && <OfficerDashboard />}
        {currentPage === 'intelligence' && <IntelligenceExplorerPage />}
        {currentPage === 'health' && <HealthMonitor />}
      </main>

      {/* Auth & Token Modal */}
      <LoginModal
        isOpen={isLoginModalOpen}
        onClose={() => setIsLoginModalOpen(false)}
        onLoginSuccess={handleLoginSuccess}
      />
    </div>
  );
}

export default App;
