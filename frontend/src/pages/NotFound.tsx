// src/pages/NotFound.tsx
import { Link } from 'react-router-dom';
import { useSEO } from '../hooks/useSEO';

const NotFound = () => {
  useSEO({
    title: '404 — Страница не найдена',
    description: 'Запрошенная страница не существует.',
    noIndex: true,
  });

  return (
    <main
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        gap: '16px',
        textAlign: 'center',
        padding: '24px',
      }}
    >
      <h1 style={{ fontSize: '4rem', margin: 0 }}>404</h1>
      <h2 style={{ margin: 0 }}>Страница не найдена</h2>
      <p style={{ color: '#a6adc8' }}>
        Запрошенная страница не существует или была перемещена.
      </p>
      <Link
        to="/"
        style={{
          marginTop: '8px',
          padding: '10px 24px',
          background: '#89b4fa',
          color: '#1e1e2e',
          borderRadius: '6px',
          textDecoration: 'none',
          fontWeight: 600,
        }}
      >
        На главную
      </Link>
    </main>
  );
};

export default NotFound;
