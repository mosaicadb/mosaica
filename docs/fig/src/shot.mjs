// Renders SVGs to PNG at 1.5 times their viewBox size: node shot.mjs FIGDIR OUTDIR NAME... (needs playwright)
import { chromium } from 'playwright';
import { readFileSync } from 'fs';
const [,, dir, out, ...names] = process.argv;
const b = await chromium.launch();
for (const n of names) {
  const src = readFileSync(`${dir}/${n}.svg`, 'utf8');
  const width = Number(src.match(/viewBox="[\d.]+ [\d.]+ ([\d.]+)/)[1]);
  const p = await b.newPage({ viewport: { width, height: 800 }, deviceScaleFactor: 1.5 });
  const svg = src.replace('<svg ', `<svg id="s" style="width:${width}px;height:auto;display:block" `);
  await p.setContent(`<html><body style="margin:0;background:#fff">${svg}</body></html>`);
  await p.locator('#s').screenshot({ path: `${out}/${n}.png`, timeout: 10000 });
  await p.close();
}
await b.close();
