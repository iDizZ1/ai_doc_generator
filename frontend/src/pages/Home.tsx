// src/pages/Home.tsx
import { Link } from 'react-router-dom';
import { useSEO } from '../hooks/useSEO';
import '../Styles/Home.css';

const Home = () => {
  useSEO({
    title: 'AI Doc Generator — автоматическая документация GitHub-репозиториев',
    description:
      'Платформа для автоматической генерации документации к GitHub-репозиториям с использованием AI и LLM-моделей.',
    canonical: '/',
    ogType: 'website',
  });

  return (
    <main className="home-container">
      <section className="hero" aria-label="Описание приложения">
        <h1>AI Doc Generator</h1>
        <p>Анализ репозиториев и генерация документации</p>
        <nav className="hero-buttons" aria-label="Навигация по входу">
          <Link to="/login" className="btn btn-primary">
            Войти
          </Link>
          <Link to="/register" className="btn btn-secondary">
            Регистрация
          </Link>
        </nav>
      </section>

      <section className="features" aria-label="Возможности приложения">
        <h2 className="visually-hidden">Ключевые возможности</h2>
        <article className="feature-card">
          <h3>AI-анализ</h3>
          <p>Использование LLM для глубокого анализа кода</p>
        </article>
        <article className="feature-card">
          <h3>Автодокументация</h3>
          <p>Генерация понятной документации к коду</p>
        </article>
        <article className="feature-card">
          <h3>Обновления</h3>
          <p>Отслеживание изменений и обновление документации кода</p>
        </article>
      </section>
    </main>
  );
};

export default Home;
