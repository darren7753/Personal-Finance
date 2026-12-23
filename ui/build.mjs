// Turns the TypeScript in this folder into the JavaScript the site serves (static/js/).
//   (run these inside the ui folder, after `npm install` once)
//   npm run build   checks the types first, then writes the files (nothing is written when a type is wrong)
//   npm run watch   the same, again after every save
//   node build.mjs --check   only says whether static/js/ is up to date (tools/hooks/pre-push runs it; needs no npm install)
// The types are blanked out and nothing else is touched: no "use strict" is added, no code is rewritten, and every line keeps its
// number, so an error in the browser points at the same line of the .ts file.
import {execFileSync} from 'node:child_process';
import {existsSync, readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';

process.removeAllListeners('warning');   // Node calls its type stripper experimental; the message says nothing useful here
const {stripTypeScriptTypes} = await import('node:module');
const from = import.meta.dirname, to = join(from, '..', 'static', 'js'), onlyCheck = process.argv.includes('--check');

if (!onlyCheck) {
  const tsc = join(from, 'node_modules', '.bin', 'tsc');
  if (!existsSync(tsc)) { console.error('TypeScript is not installed yet. Run: cd ui && npm install'); process.exit(1); }
  try { execFileSync(tsc, ['-p', from], {stdio: 'inherit'}); } catch { console.error('\nTypes are wrong (see above), so nothing was written.'); process.exit(1); }
}
const stale = [];
for (const file of readdirSync(from).filter(f => f.endsWith('.ts') && !f.endsWith('.d.ts'))) {
  const out = join(to, file.replace(/\.ts$/, '.js'));
  const js = `/* Made from ui/${file} by "npm run build". Change that file, not this one. */ ` + stripTypeScriptTypes(readFileSync(join(from, file), 'utf8'), {mode: 'strip'});
  if (existsSync(out) && readFileSync(out, 'utf8') === js) continue;
  stale.push(file);
  if (!onlyCheck) writeFileSync(out, js);
}
if (onlyCheck && stale.length) { console.error(`static/js/ is behind ui/ (${stale.join(', ')}). Run: cd ui && npm run build`); process.exit(1); }
console.log(onlyCheck ? 'static/js/ is up to date.' : stale.length ? `Written: ${stale.map(f => f.replace(/\.ts$/, '.js')).join(', ')}` : 'Nothing changed.');
