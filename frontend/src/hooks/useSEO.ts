/**
 * useSEO — хук для динамического управления мета-тегами страницы.
 * Устанавливает: title, description, canonical URL, og:* и noindex для закрытых страниц.
 */
import { useEffect } from 'react';

interface SEOOptions {
  title: string;
  description?: string;
  canonical?: string;
  noIndex?: boolean;
  ogTitle?: string;
  ogDescription?: string;
  ogType?: string;
}

const SITE_URL = 'http://localhost:5173';
const SITE_NAME = 'AI Doc Generator';

export function useSEO({
  title,
  description,
  canonical,
  noIndex = false,
  ogTitle,
  ogDescription,
  ogType = 'website',
}: SEOOptions): void {
  useEffect(() => {
    // --- <title> ---
    document.title = title.includes(SITE_NAME)
      ? title
      : `${title} | ${SITE_NAME}`;

    // --- description ---
    setMeta('name', 'description', description ?? '');

    // --- robots ---
    setMeta('name', 'robots', noIndex ? 'noindex, nofollow' : 'index, follow');

    // --- canonical ---
    const canonicalHref = canonical ? `${SITE_URL}${canonical}` : SITE_URL;
    setLink('canonical', canonicalHref);

    // --- Open Graph ---
    setMeta('property', 'og:title', ogTitle ?? document.title);
    setMeta('property', 'og:description', ogDescription ?? description ?? '');
    setMeta('property', 'og:type', ogType);
    setMeta('property', 'og:url', canonicalHref);

    // Очистка при размонтировании компонента
    return () => {
      document.title = SITE_NAME;
    };
  }, [title, description, canonical, noIndex, ogTitle, ogDescription, ogType]);
}

// ──────────────────────────────────────────────────────────────────────────
// Вспомогательные функции

function setMeta(attrName: string, attrValue: string, content: string): void {
  let el = document.querySelector<HTMLMetaElement>(
    `meta[${attrName}="${attrValue}"]`
  );
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attrName, attrValue);
    document.head.appendChild(el);
  }
  el.content = content;
}

function setLink(rel: string, href: string): void {
  let el = document.querySelector<HTMLLinkElement>(`link[rel="${rel}"]`);
  if (!el) {
    el = document.createElement('link');
    el.rel = rel;
    document.head.appendChild(el);
  }
  el.href = href;
}
