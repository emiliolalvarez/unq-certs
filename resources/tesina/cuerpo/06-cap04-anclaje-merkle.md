# Anclaje por lotes: árboles de Merkle y blockchain

> **Fuente.** `MERKLE_PROOF.md`. Estado B.

## Por qué por lotes: el costo del anclaje individual

> **Pendiente.** Una transacción por certificado no escala. Plantear el problema que el árbol resuelve; el capítulo 17 lo cuantifica.

## Árboles de Merkle

> **Pendiente.** Construcción, y la propiedad que se explota: la raíz cambia si cambia cualquier hoja.

## La prueba de inclusión

> **Pendiente.** Por qué basta el camino y no el árbol entero. Costo logarítmico.

## MerkleProof2019: CBOR y multibase

> **Pendiente.** El formato concreto: cómo se serializa la prueba, por qué CBOR, cómo se codifica en base58btc. Detalle de bytes al anexo D.

## Qué garantiza y qué no garantiza el anclaje

> **Pendiente.** Sección deliberada. El anclaje prueba que el documento existía y no cambió; no prueba que sea cierto, ni que el emisor tuviera autoridad, ni que siga vigente. Esta distinción sostiene el capítulo 5.
