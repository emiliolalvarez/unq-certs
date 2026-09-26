# Integridad documental: canonicalización y hashing

> **Fuente.** `MERKLE_PROOF.md` (292 líneas) y el ensayo cruzado de canonicalización (commit `b2074cb`). Estado B.

## El problema de la forma: mismo significado, distintos bytes

> **Pendiente.** Por qué no se puede hashear el JSON tal cual llega. Orden de claves, espacios en blanco, representación de números.

## JSON-LD y el grafo RDF

> **Pendiente.** Cómo el contexto convierte un objeto JSON en un grafo de tripletas, que es lo que realmente se canoniza.

## URDNA2015

> **Pendiente.** El algoritmo, a nivel de qué garantiza, no de sus pasos internos. La propiedad que importa: dos documentos semánticamente iguales producen la misma serialización.

## Hashing del documento canonizado

> **Pendiente.** De la N-Quads al digest. Qué queda dentro y qué queda fuera del hash —esta distinción es la que después explica la vulnerabilidad de la revocación fuera del hash, en el capítulo 16.

## Riesgo de divergencia entre implementaciones

> **Pendiente.** El emisor canoniza en Python (`pyld`) y las herramientas del ecosistema en JavaScript (`jsonld.js`). Si divergen, el certificado deja de verificar. Cómo se cubrió: pruebas de estabilidad de hash entre servicios.
