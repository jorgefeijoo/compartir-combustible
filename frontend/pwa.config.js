// PWA settings (RNF-1): the app can be installed on the phone. The service
// worker only caches the app shell; API data and photos always come from the
// server, so nothing private or stale is kept in the cache.

export const manifest = {
  name: 'Compartir combustible',
  short_name: 'Combustible',
  description: 'Turnos, kilómetros y gastos de combustible de un coche compartido.',
  lang: 'es',
  start_url: '/',
  scope: '/',
  display: 'standalone',
  orientation: 'portrait',
  background_color: '#f5f6f8',
  theme_color: '#2457d6',
  icons: [
    { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
    { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
    { src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
  ],
}

export const pwaOptions = {
  registerType: 'autoUpdate',
  injectRegister: 'auto',
  includeAssets: ['favicon.svg', 'icons/apple-touch-icon.png'],
  manifest,
  workbox: {
    globPatterns: ['**/*.{js,css,html,svg,png,webmanifest}'],
    navigateFallback: '/index.html',
    navigateFallbackDenylist: [/^\/api\//],
    cleanupOutdatedCaches: true,
  },
}
