import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const records = require('./plain-data.json');
const data = require('./object-data.json');
assert.equal(records.length, 2);
assert.equal(data.items[0].id,'alpha');
