import { shotsA } from './shots_a.js';
import { shotsB } from './shots_b.js';
import { shotsC } from './shots_c.js';
export const PIPELINE = 'cine'; export const SHADOW = 'pcf';
export const CAPTIONS = { hilite: ['1966', 'stole', 'dog', 'world', 'cup', 'pickles', 'corbett', 'ransom', 'fifteen', 'brazil', 'rio', 'never', 'nobody', 'stolen', 'trophy', 'found'], speaker: '#ffd870' };
export function buildShots(timing) { return [...shotsA(), ...shotsB(), ...shotsC()]; }
