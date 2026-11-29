import { readRegistryJson } from './registry-source.mjs';
export const getExample = url => readRegistryJson(url);
