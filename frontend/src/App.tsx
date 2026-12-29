import { useCallback, useState } from 'react';
import { clearStoredToken, getStoredToken } from './api/client';
import { CandidateSearchPage } from './components/CandidateSearchPage';
import { LoginPage } from './components/LoginPage';

export default function App() {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => Boolean(getStoredToken()));
  const [sessionMessage, setSessionMessage] = useState<string | null>(null);

  const handleLoginSuccess = useCallback(() => {
    setSessionMessage(null);
    setIsAuthenticated(true);
  }, []);

  const handleUnauthorized = useCallback((message: string) => {
    clearStoredToken();
    setSessionMessage(message);
    setIsAuthenticated(false);
  }, []);

  const handleLogout = useCallback(() => {
    clearStoredToken();
    setSessionMessage(null);
    setIsAuthenticated(false);
  }, []);

  if (!isAuthenticated) {
    return <LoginPage onSuccess={handleLoginSuccess} sessionMessage={sessionMessage} />;
  }

  return (
    <CandidateSearchPage
      onUnauthorized={handleUnauthorized}
      onLogout={handleLogout}
    />
  );
}
