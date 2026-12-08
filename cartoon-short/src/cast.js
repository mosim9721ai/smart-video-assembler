// Cast of original characters for "The Great Stink".
export const CAST = {
  gent: { skin: '#f7dcc4', coat: '#2f6f5e', waistcoat: '#e2b34a', tie: '#b8323f', hat: 'top', hatColor: '#3a2f45', hair: 'short', hairColor: '#7a4a2a', facial: { mutton: true } },
  disraeli: { skin: '#f3d6bd', coat: '#2b2740', waistcoat: '#d94f7a', tie: '#f0e6d0', hat: null, hair: 'curly', hairColor: '#2b2230', facial: { goatee: true }, width: 0.92 },
  bazalgette: { skin: '#f6d9c0', coat: '#3a3550', waistcoat: '#7a8c9e', tie: '#2b2233', hat: 'top', hatColor: '#2e2838', hair: 'side', hairColor: '#5b3b2b', facial: { mustache: 'walrus', mutton: true } },
  snow: { skin: '#f5dac2', coat: '#4a3b35', waistcoat: '#5e6b4a', tie: '#2a2a3a', hat: null, hair: 'side', hairColor: '#6a4632', facial: { mutton: true } },
  boatman: { skin: '#e9b98f', coat: '#ece3cf', sleeve: '#ece3cf', stripes: '#3d6fb0', collar: false, coatTails: false, pants: '#5a4a3a', hat: 'cap', hatColor: '#6b5a48', hair: 'short', hairColor: '#4a3020', facial: { mustache: 'handlebar' } },
  newsboy: { kid: true, skin: '#f2cfae', coat: '#e7dcc4', sleeve: '#e7dcc4', suspenders: '#8a3b3b', collar: false, coatTails: false, pants: '#55607a', hat: 'cap', hatColor: '#7a6a55', hair: 'messy', hairColor: '#b0703a' },
  worker: { skin: '#e6b48a', coat: '#d8cdb5', sleeve: '#d8cdb5', apron: '#7a8fa0', collar: false, coatTails: false, pants: '#4d4a5a', hat: 'cap', hatColor: '#4f6a5a', hair: 'short', hairColor: '#3a2a20' },
  digger: { skin: '#d9a57e', coat: '#c9b48e', sleeve: '#c9b48e', suspenders: '#5a3b2b', collar: false, coatTails: false, pants: '#4a4655', hat: 'helmet', hatColor: '#8a6a4a', hair: 'short', hairColor: '#2e2018', facial: { mustache: 'thin' } },
  digger2: { skin: '#b9825c', coat: '#a9b8a0', sleeve: '#a9b8a0', suspenders: '#4a3b2b', collar: false, coatTails: false, pants: '#3e4a5a', hat: 'cap', hatColor: '#5a4a3a', hair: 'short', hairColor: '#1e1814' },
  lady: { skin: '#f6dcc6', dress: '#5b7fc4', apron: null, hat: 'bonnet', hatColor: '#f1e2c6', hatBand: '#d0506a', hair: 'bun', hairColor: '#8a4b2b', nose: true, sleeve: '#5b7fc4' },
  lady2: { skin: '#e2b08a', dress: '#b5546a', apron: '#f1ead8', hat: null, hair: 'bun', hairColor: '#3a2620', sleeve: '#b5546a' },
  kidA: { kid: true, skin: '#f4d2b2', coat: '#d5584a', sleeve: '#d5584a', collar: false, coatTails: false, pants: '#3e4f7a', hair: 'messy', hairColor: '#6a3a22' },
  kidB: { kid: true, skin: '#c99068', dress: '#f0c24a', hair: 'bun', hairColor: '#2a1c16', sleeve: '#f0c24a' },
};

// Members of Parliament: variations on the gentleman.
const MP_COATS = ['#2f6f5e', '#7a2f3f', '#2e3f6e', '#5a4632', '#3b3b4a', '#6a5a2a', '#2f5a72', '#5d2e5a'];
const MP_VESTS = ['#e2b34a', '#c9d3e0', '#b8323f', '#8fae5a', '#e8dcc0', '#d98a3a'];
const MP_HAIR = ['#7a4a2a', '#c9c4bd', '#3a2a22', '#a0682e', '#8e8a86', '#5b3b2b'];
const MP_SKIN = ['#f7dcc4', '#f2d0b4', '#f9e2cf', '#efcfb0'];
export function mpSpec(i) {
  const facial = [{ mutton: true }, { beard: true }, { mustache: 'handlebar' }, {}, { mutton: true, mustache: 'thin' }, { beard: true, mutton: true }][i % 6];
  return {
    skin: MP_SKIN[i % 4], coat: MP_COATS[i % MP_COATS.length], waistcoat: MP_VESTS[(i * 5) % MP_VESTS.length],
    tie: ['#b8323f', '#f0e6d0', '#2b2233', '#3d5a9a'][i % 4], hat: i % 3 === 2 ? null : 'top', hatColor: ['#3a2f45', '#2b2533', '#4a3a2a'][i % 3],
    hair: ['short', 'bald', 'side'][i % 3], hairColor: MP_HAIR[(i * 3) % MP_HAIR.length], facial, width: 0.95 + (i % 4) * 0.06,
  };
}
