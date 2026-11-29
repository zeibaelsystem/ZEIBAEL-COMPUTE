import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const manifest = require('./manifest.json');
assert.equal(manifest.name, 'synthetic');
