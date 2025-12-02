#!/usr/bin/env node
const keyto = require('@trust/keyto');

function usageAndExit(msg) {
  if (msg) console.error(`ERROR: ${msg}\n`);
  console.error(`Uso:
  node key2jwk.js --pk <privateKeyHex>
  node key2jwk.js <privateKeyHex>

Notas:
  - La private key debe ser hex (32 bytes => 64 chars), con o sin prefijo 0x.
`);
  process.exit(1);
}

function readArg(args, name) {
  const idx = args.indexOf(name);
  if (idx === -1) return null;
  return args[idx + 1] ?? null;
}

const args = process.argv.slice(2);
let pk = readArg(args, '--pk') || readArg(args, '-k') || args[0];

if (!pk) usageAndExit('Falta la private key.');
pk = pk.trim().replace(/^0x/i, '');

if (!/^[0-9a-fA-F]+$/.test(pk)) usageAndExit('La private key debe ser hexadecimal.');
if (pk.length !== 64) usageAndExit(`Longitud inválida: ${pk.length}. Se esperaba 64 caracteres hex (32 bytes).`);

try {
  // 'blk' => secp256k1 (blockchain) en keyto
  const keyJwk = keyto.from(pk, 'blk').toJwk('public');
  console.log(JSON.stringify(keyJwk, null, 2));
} catch (e) {
  usageAndExit(e?.message || String(e));
}
