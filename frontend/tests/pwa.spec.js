import { describe, it, expect } from 'vitest'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { manifest, pwaOptions } from '../pwa.config.js'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const publicFile = (path) => resolve(root, 'public', path.replace(/^\//, ''))

/** Width and height from the IHDR chunk of a PNG file. */
function pngSize(path) {
  const bytes = readFileSync(path)
  expect(bytes.subarray(1, 4).toString('latin1')).toBe('PNG')
  return `${bytes.readUInt32BE(16)}x${bytes.readUInt32BE(20)}`
}

describe('PWA (RNF-1)', () => {
  it('has the manifest fields a phone needs to install the app', () => {
    expect(manifest).toMatchObject({
      name: 'Compartir combustible',
      short_name: 'Combustible',
      lang: 'es',
      start_url: '/',
      scope: '/',
      display: 'standalone',
    })
    const html = readFileSync(resolve(root, 'index.html'), 'utf8')
    expect(html).toContain(`<meta name="theme-color" content="${manifest.theme_color}" />`)
  })

  it('declares 192 and 512 px icons, plus a maskable one, that exist with those sizes', () => {
    const sizes = manifest.icons.map((icon) => `${icon.sizes} ${icon.purpose ?? 'any'}`)
    expect(sizes).toEqual(expect.arrayContaining(['192x192 any', '512x512 any', '512x512 maskable']))
    for (const icon of manifest.icons) {
      expect(icon.type).toBe('image/png')
      expect(existsSync(publicFile(icon.src)), icon.src).toBe(true)
      expect(pngSize(publicFile(icon.src))).toBe(icon.sizes)
    }
  })

  it('has an icon for the iPhone home screen', () => {
    const html = readFileSync(resolve(root, 'index.html'), 'utf8')
    expect(html).toContain('<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png" />')
    expect(pngSize(publicFile('icons/apple-touch-icon.png'))).toBe('180x180')
  })

  it('never answers API requests from the service worker cache', () => {
    const { workbox } = pwaOptions
    expect(workbox.navigateFallbackDenylist.some((pattern) => pattern.test('/api/v1/shifts/1/photos/start'))).toBe(true)
    expect(workbox.runtimeCaching ?? []).toEqual([])
    expect(workbox.globPatterns.join()).not.toContain('api')
  })
})
