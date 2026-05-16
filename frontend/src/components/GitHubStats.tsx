/**
 * GitHubStats — компонент отображения публичной статистики GitHub-репозитория.
 *
 * Возможности:
 * - Состояние загрузки (skeleton)
 * - Пустое состояние (URL не подходит или не GitHub)
 * - Состояние ошибки (API недоступен) — graceful degradation
 * - Отображение: звёзды, форки, issues, язык, топики, лицензия
 */
import { useEffect, useState } from 'react';
import './GitHubStats.css';

interface GitHubStatsData {
  full_name: string;
  description: string | null;
  stars: number;
  forks: number;
  open_issues: number;
  language: string | null;
  topics: string[];
  html_url: string;
  homepage: string | null;
  pushed_at: string | null;
  license_name: string | null;
}

interface Props {
  repoUrl: string;
}

const viteApi = import.meta.env.VITE_API_URL as string | undefined;
const API_BASE = viteApi !== undefined ? viteApi : 'http://localhost:8000';

function parseGitHubUrl(url: string): { owner: string; repo: string } | null {
  try {
    const match = url.match(/github\.com\/([^/]+)\/([^/]+?)(?:\.git)?(?:\/|$)/);
    if (!match) return null;
    return { owner: match[1], repo: match[2] };
  } catch {
    return null;
  }
}

const GitHubStats = ({ repoUrl }: Props) => {
  const [data, setData] = useState<GitHubStatsData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const parsed = parseGitHubUrl(repoUrl);
    if (!parsed) {
      setData(null);
      setError(null);
      return;
    }

    let cancelled = false;
    setLoading(true);
    setError(null);
    setData(null);

    fetch(
      `${API_BASE}/api/v1/github/repo-stats?owner=${encodeURIComponent(parsed.owner)}&repo=${encodeURIComponent(parsed.repo)}`,
      { signal: AbortSignal.timeout(15_000) }
    )
      .then(async (res) => {
        if (!res.ok) {
          const body = await res.json().catch(() => ({}));
          throw new Error(body.detail || `HTTP ${res.status}`);
        }
        return res.json() as Promise<GitHubStatsData>;
      })
      .then((json) => {
        if (!cancelled) setData(json);
      })
      .catch((err) => {
        if (!cancelled) {
          // graceful degradation — показываем ошибку, не ломаем страницу
          setError(err.message || 'GitHub API недоступен');
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => { cancelled = true; };
  }, [repoUrl]);

  // Не показываем блок, если URL не является GitHub-ссылкой
  if (!parseGitHubUrl(repoUrl)) return null;

  return (
    <section className="github-stats" aria-label="GitHub статистика репозитория">
      <h3 className="github-stats__title">GitHub статистика</h3>

      {loading && (
        <div className="github-stats__skeleton" aria-busy="true" aria-label="Загрузка...">
          <div className="skeleton-line" />
          <div className="skeleton-line short" />
          <div className="skeleton-badges" />
        </div>
      )}

      {!loading && error && (
        <p className="github-stats__error" role="alert">
          Не удалось загрузить данные GitHub: {error}
        </p>
      )}

      {!loading && !error && data && (
        <>
          <p className="github-stats__name">
            <a href={data.html_url} target="_blank" rel="noopener noreferrer">
              {data.full_name}
            </a>
          </p>
          {data.description && (
            <p className="github-stats__description">{data.description}</p>
          )}

          <ul className="github-stats__badges" aria-label="Статистика">
            <li className="github-stats__badge stars" title="Звёзды">
              ★ {data.stars.toLocaleString()}
            </li>
            <li className="github-stats__badge forks" title="Форки">
              ⑂ {data.forks.toLocaleString()}
            </li>
            <li className="github-stats__badge issues" title="Открытые issues">
              ● {data.open_issues} issues
            </li>
            {data.language && (
              <li className="github-stats__badge language">{data.language}</li>
            )}
            {data.license_name && (
              <li className="github-stats__badge license">{data.license_name}</li>
            )}
          </ul>

          {data.topics.length > 0 && (
            <ul className="github-stats__topics" aria-label="Топики">
              {data.topics.map((t) => (
                <li key={t} className="github-stats__topic">{t}</li>
              ))}
            </ul>
          )}

          {data.pushed_at && (
            <p className="github-stats__meta">
              Последний push:{' '}
              {new Date(data.pushed_at).toLocaleDateString('ru-RU')}
            </p>
          )}
        </>
      )}
    </section>
  );
};

export default GitHubStats;
