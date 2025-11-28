const keyto = require('@trust/keyto');
const ec = require('elliptic').ec;
const secp256k1 = require('secp256k1');
const keccak256 = require('js-sha3').keccak256;

const YOUR_PRIVATE_KEY =  process.argv[2];
const keyJwk  = keyto.from(YOUR_PRIVATE_KEY, 'blk').toJwk('public');

const uncompressedPublicKey = keyto.from(keyJwk, 'jwk').toString('blk', 'public');
const compressed = secp256k1.publicKeyConvert(Buffer.from(uncompressedPublicKey, 'hex'),true);
const publicKeyHex = Buffer.from(compressed).toString('hex');

// referred to publicKeyUInt8ArrayFromJwk
let publicKeyBuffer = Buffer.from(publicKeyHex, 'hex');
let padding = 32 - publicKeyBuffer.length;
while (padding > 0) {
  publicKeyBuffer = Buffer.concat([Buffer.from('00', 'hex'), publicKeyBuffer]);
  padding--;
}

// referred to computeEthereumAddressFromPublicKey
const publicKeyString = publicKeyBuffer.toString('hex');
const ellipticCurve = new ec('secp256k1');
const decodedPublicKey = ellipticCurve.keyFromPublic(publicKeyString, 'hex');
const publicKeyUncompressed = decodedPublicKey.getPublic().encode('hex').slice(2);
const address = keccak256(Buffer.from(publicKeyUncompressed, 'hex')).slice(64 - 40);

console.log(publicKeyHex);
console.log(`0x${address.toString()}`);