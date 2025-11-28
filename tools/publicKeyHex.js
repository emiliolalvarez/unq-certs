#!/usr/bin/env node
const { secp256k1 } = require("ethereum-cryptography/secp256k1");
const { bytesToHex, hexToBytes } = require("ethereum-cryptography/utils");

const pkHex =  process.argv[2];
const priv = hexToBytes(pkHex);
const pubCompressed = secp256k1.getPublicKey(priv, true);
const hex = bytesToHex(pubCompressed);
console.log(hex);
console.log("len =", hex.length);