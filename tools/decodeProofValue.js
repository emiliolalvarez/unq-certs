"use strict";

const fs = require("fs");
const cbor = require("cbor");

function toBuffer(x) {
  if (Buffer.isBuffer(x)) return x;
  if (x instanceof Uint8Array) return Buffer.from(x);
  if (typeof x === "string") {
    // si viene "0x...", lo parseamos como hex; si no, como utf8
    if (x.startsWith("0x")) return Buffer.from(x.slice(2), "hex");
    return Buffer.from(x, "utf8");
  }
  throw new TypeError(`Unsupported type for buffer conversion: ${typeof x}`);
}

// En tu output, muchos valores son bytes CBOR que contienen un text-string (0x78 ..)
function decodeInnerCborMaybe(x) {
  const buf = toBuffer(x);

  // 0x78 = CBOR text string con largo en 1 byte
  if (buf.length >= 2 && buf[0] === 0x78) {
    const len = buf[1];
    return buf.slice(2, 2 + len).toString("utf8");
  }

  // 0x79 = CBOR text string con largo en 2 bytes (por si aparece)
  if (buf.length >= 3 && buf[0] === 0x79) {
    const len = buf.readUInt16BE(1);
    return buf.slice(3, 3 + len).toString("utf8");
  }

  // fallback: devolvemos hex
  return "0x" + buf.toString("hex");
}

// Convierte tu estructura [[k,v],[k,v]...] usando el keymap merkle-proof-2019
function toReadable(decoded) {
  const kv = new Map(decoded);

  const merkleRoot = decodeInnerCborMaybe(kv.get(0));
  const targetHash = decodeInnerCborMaybe(kv.get(1));

  const path = (kv.get(3) || []).map(([sideId, h]) => {
    const hash = decodeInnerCborMaybe(h);
    return sideId === 0 ? { left: hash } : { right: hash };
  });

  const anchorsRaw = kv.get(2) || [];
  const anchors = anchorsRaw.map((anchorTriples) => {
    // anchorTriples == [ [0, blockchainId], [1, network], [2, tx] , ...]
    const a = new Map(anchorTriples);

    const blockchainId = a.get(0);
    const network = a.get(1);
    const transaction = decodeInnerCborMaybe(a.get(2));

    const blockchain =
      blockchainId === 1 ? "eth" :
      blockchainId === 0 ? "btc" :
      `unknown(${blockchainId})`;

    return { blockchain, network, transaction };
  });

  return { merkleRoot, targetHash, path, anchors };
}

(async () => {
  const arg = process.argv[2];
  if (!arg) {
    console.error("Usage:");
    console.error("  node prettyDecodeProofValue.js <certificate.json>");
    console.error("  node prettyDecodeProofValue.js '<proofValue>'");
    process.exit(1);
  }

  const { base58btc } = await import("multiformats/bases/base58");

  let proofValue = arg;

  if (fs.existsSync(arg) && fs.statSync(arg).isFile()) {
    const cert = JSON.parse(fs.readFileSync(arg, "utf8"));
    proofValue = cert?.proofValue || cert?.proof?.proofValue;
  }

  if (!proofValue || typeof proofValue !== "string" || proofValue[0] !== "z") {
    console.error("Could not find a multibase base58btc proofValue starting with 'z'.");
    process.exit(2);
  }

  const bytes = base58btc.decode(proofValue);
  const decoded = cbor.decodeFirstSync(bytes);
  const readable = toReadable(decoded);

  console.log(JSON.stringify(readable, null, 2));
})().catch((e) => {
  console.error(e && e.stack ? e.stack : e);
  process.exit(99);
});
