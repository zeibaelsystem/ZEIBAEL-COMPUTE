import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { readRegistryText, readRegistryJson } from './registry-source.mjs';

test('reads current UTF-8 text and JSON using a file URL, without caching', () => {
  const dir = mkdtempSync(join(tmpdir(), 'registry-source-'));
  try {
    const path = join(dir, 'data space.json');
    const url = pathToFileURL(path);
    const first = JSON.stringify({ name: 'é', n: 1 });
    writeFileSync(path, first);
    assert.equal(readRegistryText(url), first);
    assert.deepEqual(readRegistryJson(url), { name: 'é', n: 1 });
    writeFileSync(path, '{"n":2}');
    assert.deepEqual(readRegistryJson(url), { n: 2 });
    writeFileSync(path, '{');
    assert.throws(() => readRegistryJson(url), SyntaxError);
    assert.throws(() => readRegistryText(pathToFileURL(join(dir, 'missing'))), { code: 'ENOENT' });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
