import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

function check(source, label) {
  const result = spawnSync(process.execPath, ['--check', '--input-type=module'], {
    input: source, encoding: 'utf8',
  });
  if (result.status !== 0) {
    process.stderr.write(result.stderr || result.stdout || \`Syntax check failed: \${label}\n\`);
    process.exit(result.status || 1);
  }
}

for (const path of ['protocol.js', 'transport.js', 'log.js']) {
  check(readFileSync(new URL(path, import.meta.url), 'utf8'), path);
}

for (const page of ['index.html', 'receiver.html']) {
  const html = readFileSync(new URL(page, import.meta.url), 'utf8');
  const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)];
  if (scripts.length !== 1 || !/type=["']module["']/.test(scripts[0][0])) {
    throw new Error(\`\${page}: expected exactly one module script block\`);
  }
  check(scripts[0][1], \`\${page}:inline-module\`);
}

console.log('Measurement tool JavaScript syntax: PASS');
