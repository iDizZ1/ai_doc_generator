/// <reference types="vite/client" />

// Объявление CSS-модулей для TypeScript
declare module '*.css' {
  const content: Record<string, string>;
  export default content;
}
