// Original cast for "The Rat Tail Bounty" (Hanoi, 1902). Period-appropriate clothes:
// French colonial officials in white linen and sun helmets; Vietnamese townspeople in
// tunics, head cloths and non la (conical hats).
export const CAST = {
  // the municipal official who runs the bounty (our recurring French character)
  official: { skin: '#f6d8bf', coat: '#efe9dc', pants: '#e3dccb', shirt: '#ffffff', tie: '#2a3a6a', waistcoat: null, coatTails: false,
    hat: 'pith', hatColor: '#f1ead6', hatBand: '#8a6a44', hair: 'short', hairColor: '#6a3e26', facial: { mustache: 'handlebar' }, shoes: '#6a4a32', width: 1.04 },
  // the big boss who declares war on rats
  boss: { skin: '#f4cfb2', coat: '#f1ebdc', pants: '#e6dfcf', shirt: '#ffffff', tie: '#7a1f2f', sash: '#c23b3b', coatTails: false,
    hat: 'pith', hatColor: '#f4eedc', hatBand: '#3a2f45', hair: 'bald', hairColor: '#8e8a86', facial: { mustache: 'walrus', mutton: true }, shoes: '#3a2a2a', width: 1.22 },
  clerk: { skin: '#f7dcc4', coat: '#d8ccae', pants: '#4a4655', shirt: '#f4efe6', tie: '#3d5a9a', waistcoat: '#8a7a5a', coatTails: false,
    hat: null, hair: 'side', hairColor: '#3a2a22', facial: { mustache: 'thin' }, width: 0.9 },
  lady: { skin: '#f8dfc9', dress: '#c9a2d8', sleeve: '#c9a2d8', hat: 'picture', hatColor: '#f3ead6', hatBand: '#e86a8a', hair: 'bun', hairColor: '#a0622e' },
  // Vietnamese rat catchers hired to go down into the sewers
  catcher: { skin: '#e2ad83', coat: '#6b4f3a', sleeve: '#6b4f3a', collar: false, coatTails: false, pants: '#3d3a4a', rolled: true,
    hat: 'wrap', hatColor: '#2e3550', hair: 'short', hairColor: '#1e1814', shoes: '#5a4030' },
  catcher2: { skin: '#d9a072', coat: '#3e4a5e', sleeve: '#3e4a5e', collar: false, coatTails: false, pants: '#5a4a3a', rolled: true,
    hat: 'conical', hatColor: '#e6cf8f', hair: 'short', hairColor: '#1a1414', facial: { mustache: 'thin' }, shoes: '#5a4030' },
  catcher3: { skin: '#e8b48c', coat: '#8a6a4a', sleeve: '#8a6a4a', collar: false, coatTails: false, pants: '#2f3a4a', rolled: true,
    hat: 'wrap', hatColor: '#7a2f2a', hair: 'short', hairColor: '#1e1814', shoes: '#5a4030', width: 0.92 },
  // the clever hunter who works out the trick
  hunter: { skin: '#e5b088', coat: '#8a5a3a', sleeve: '#8a5a3a', collar: false, coatTails: false, pants: '#3a3a48', rolled: true,
    hat: 'wrap', hatColor: '#b8443a', hair: 'short', hairColor: '#1a1414', shoes: '#5a4030' },
  farmer: { skin: '#d39b6e', coat: '#5e6e4a', sleeve: '#5e6e4a', collar: false, coatTails: false, pants: '#3a3a44', rolled: true,
    hat: 'conical', hatColor: '#ead49a', hair: 'short', hairColor: '#1a1414', shoes: '#5a4030', width: 1.05 },
  vendor: { skin: '#e9b892', dress: '#3f5f7a', sleeve: '#3f5f7a', apron: '#c9a35a', hat: 'conical', hatColor: '#efd9a0', hair: 'long', hairColor: '#1a1416' },
  scholar: { skin: '#e8b58d', coat: '#24324e', sleeve: '#24324e', tunic: '#24324e', mandarin: '#d9b45a', collar: false, coatTails: false, pants: '#efe9dc',
    hat: 'turban', hatColor: '#1f1f2a', hair: 'short', hairColor: '#1a1414', facial: { goatee: true, mustache: 'thin' }, shoes: '#2a2228' },
  kid: { kid: true, skin: '#e3ae86', coat: '#e0c48a', sleeve: '#e0c48a', collar: false, coatTails: false, pants: '#4a4a5a', hair: 'messy', hairColor: '#1a1414' },
  puller: { skin: '#dba67c', coat: '#c9b48e', sleeve: '#c9b48e', collar: false, coatTails: false, pants: '#3a3a44', rolled: true,
    hat: 'conical', hatColor: '#e2c98a', hair: 'short', hairColor: '#1a1414', shoes: '#5a4030' },
  madame: { skin: '#f6dcc6', dress: '#9ec4a8', sleeve: '#9ec4a8', hat: 'picture', hatColor: '#fbf4e6', hatBand: '#f0a040', plume: '#ffffff', hair: 'bun', hairColor: '#5a3424' },
};

// townspeople for queues and crowds: variations on the locals
const COATS = ['#6b4f3a', '#3e4a5e', '#8a6a4a', '#5e6e4a', '#4a3e5a', '#7a5a3a', '#2f4a5a', '#9a7a52'];
const PANTS = ['#3d3a4a', '#5a4a3a', '#2f3a4a', '#3a3a44', '#e6dccb'];
const SKIN = ['#e2ad83', '#d9a072', '#e8b48c', '#dba67c', '#cf9566'];
const HATS = [['conical', '#e6cf8f'], ['wrap', '#2e3550'], ['wrap', '#7a2f2a'], [null, null], ['conical', '#ead49a'], ['turban', '#1f1f2a']];
export function localSpec(i) {
  const [hat, hatColor] = HATS[i % HATS.length];
  if (i % 5 === 3) return { skin: SKIN[i % 5], dress: COATS[(i * 3) % 8], sleeve: COATS[(i * 3) % 8], hat: 'conical', hatColor: '#efd9a0', hair: 'long', hairColor: '#1a1416' };
  return { skin: SKIN[i % 5], coat: COATS[i % 8], sleeve: COATS[i % 8], collar: false, coatTails: false, pants: PANTS[i % 5], rolled: i % 2 === 0,
    hat, hatColor, hair: 'short', hairColor: '#1a1414', shoes: '#5a4030', facial: i % 4 === 1 ? { mustache: 'thin' } : {}, width: 0.92 + (i % 3) * 0.06 };
}
