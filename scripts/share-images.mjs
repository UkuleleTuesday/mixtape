// Renders the link-preview images (og:image) from scripts/share-images.html.
// Usage: node scripts/share-images.mjs   (needs Playwright with Chromium)
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');

const root = fileURLToPath(new URL('..', import.meta.url));
const types = { '.html': 'text/html', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.ttf': 'font/ttf', '.woff2': 'font/woff2' };
const outputs = {
  home: 'site/share.jpg',
  'advent-2026': 'site/advent-2026/assets/share.jpg',
  'advent-2025': 'site/advent-2025/assets/share.jpg',
};

// Served over http, not file://, so the pixel fonts load.
const server = createServer(async (req, res) => {
  const path = join(root, normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  try {
    const content = await readFile(path);
    res.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream' });
    res.end(content);
  } catch {
    res.writeHead(404).end();
  }
}).listen(0);

const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto(`http://localhost:${server.address().port}/scripts/share-images.html`);
  await page.evaluate(() => document.fonts.ready);
  for (const [id, out] of Object.entries(outputs)) {
    await page.locator(`#${id}`).screenshot({ path: join(root, out), type: 'jpeg', quality: 85 });
    console.log(out);
  }
} finally {
  await browser.close();
  server.close();
}
