// "The Dog That Saved the World Cup": 28 shots, composed from three part files.
import { shotsA } from './shots_a.js';

export const PIPELINE = 'cine';
export const SHADOW = 'pcf';
export const CAPTIONS = {
  hilite: ['1966', 'stole', 'dog', 'world', 'cup', 'pickles', 'corbett', 'ransom', 'fifteen', 'brazil', 'rio', 'never', 'nobody', 'stolen', 'trophy', 'found'],
  speaker: '#ffd870',
};

export function buildShots(timing) {
  return [...shotsA()];
}
