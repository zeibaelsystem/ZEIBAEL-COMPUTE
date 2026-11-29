import { readFileSync } from 'node:fs';

// Read on each call; no cache and no external I/O.
export function readRegistryText(url) {
  return readFileSync(url, 'utf8');
}

export function readRegistryJson(url) {
  return JSON.parse(readRegistryText(url));
}
