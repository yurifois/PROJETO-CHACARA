import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const path = (name) => fileURLToPath(new URL(name, import.meta.url));
const output = path('./dist');

mkdirSync(output, { recursive: true });
cpSync(path('./public'), output, { recursive: true });
execFileSync(process.execPath, [path('./src/package.mjs'), path('./dist/index.html')], {
  stdio: 'inherit',
});
