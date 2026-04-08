# Propuesta del Seminario de Capacitación Profesional en Informática

---

Bernal, `7` de `abril` de 2026

Al Director de la Carrera de la Licenciatura en Informática
Departamento de Ciencia y Tecnología
Universidad Nacional de Quilmes
`Licenciada Denise Pari`

**Asunto:** Propuesta del Seminario de Capacitación Profesional de Informática

---

Me dirijo a Usted para presentar mi propuesta de SCPI de Licenciatura en Informática. El tema del trabajo es: **Implementación de un sistema de emisión y verificación de certificados académicos digitales basado en Blockcerts para la Universidad Nacional de Quilmes**, y será coordinado por `Daniel Palazzo`.

Adjunto con esta nota la justificación y relevancia del tema seleccionado, los objetivos, el lugar donde se ha de realizar el mismo y el plan de trabajo, según el reglamento vigente.

Poseo aprobadas el `100%` de las materias del Ciclo Superior de la Carrera.

Sin otro particular saluda atentamente.

Emilio Luciano Alvarez.

---

## 1. Justificación y relevancia del tema

### 1.1. Contexto

La emisión de títulos y certificados académicos en formato papel enfrenta problemas crecientes de verificabilidad, costos de gestión y tiempos de emisión. En un contexto donde la movilidad académica y laboral demanda mecanismos ágiles de validación de credenciales, las universidades necesitan sistemas que permitan emitir certificados verificables de forma independiente, sin depender de una autoridad central de consulta.

**Blockcerts** es un estándar abierto, mantenido por la organización *blockchain-certificates* (https://github.com/blockchain-certificates), que permite emitir credenciales digitales alineadas con el modelo **W3C Verifiable Credentials**. El certificado se ancla criptográficamente en una blockchain pública (Ethereum), de modo que cualquier tercero puede verificar su autenticidad sin contactar a la universidad emisora. Blockcerts utiliza un esquema de firma basado en árboles de Merkle (`MerkleProof2019` / `DataIntegrityProof`) y soporta identificadores descentralizados (`did:web`) como método de verificación.

El ecosistema Blockcerts se compone de varios módulos independientes:

- **cert-tools** (Python): Genera certificados JSON-LD sin firmar a partir de una plantilla y un listado de destinatarios (CSV).
- **cert-issuer** (Python): Construye un árbol de Merkle con los hashes de los certificados, ancla la raíz en una blockchain Ethereum y genera los certificados firmados con la prueba criptográfica (`proof`).
- **blockcerts-verifier** (JavaScript/Web Components): Interfaz web que permite verificar la autenticidad de un certificado, validando la estructura, la prueba criptográfica y la transacción on-chain.
- **cert-verifier-js** (JavaScript): Biblioteca de verificación utilizada internamente por el verificador web.

Sin embargo, estos módulos no están diseñados para funcionar como un sistema integrado listo para usar. Cada uno tiene sus propias dependencias, configuración y requisitos de entorno, y presentan incompatibilidades con versiones actuales de sus dependencias (Python 3.x, web3.py 6+, Node.js 20+).

### 1.2. Relevancia

Este trabajo es relevante porque aborda un problema real de la propia Universidad Nacional de Quilmes: la posibilidad de emitir certificados académicos digitales verificables de forma autónoma, utilizando estándares internacionales de interoperabilidad (W3C Verifiable Credentials, Decentralized Identifiers). La implementación propuesta permitiría además una futura integración con la **Blockchain Federal Argentina (BFA)**, una red Ethereum operada por instituciones públicas argentinas con transacciones gratuitas, donde el Ministerio de Educación y el SIU ya son usuarios, y que cuenta con un caso de uso documentado de Títulos Académicos.

### 1.3. Antecedentes

La UNQ ha manifestado interés en la emisión de certificados digitales verificables mediante blockchain. Los módulos upstream de Blockcerts proveen la funcionalidad base, pero requieren un trabajo significativo de integración, containerización, resolución de incompatibilidades y adaptación al contexto institucional de la universidad. El presente trabajo se propone desarrollar esa implementación completa.

---

## 2. Objetivos

### 2.1. Objetivo general

Diseñar e implementar un sistema integrado de emisión y verificación de certificados académicos digitales basado en el estándar Blockcerts para la Universidad Nacional de Quilmes, resolviendo las incompatibilidades de los módulos upstream, containerizando el entorno completo mediante Docker, y proponiendo mejoras que habiliten su adopción institucional y su futura integración con la Blockchain Federal Argentina.

### 2.2. Objetivos específicos

1. **Diseñar e implementar la arquitectura Docker del sistema**: Orquestar los cuatro servicios del ecosistema Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `did-resolver`) mediante Docker Compose, con configuración centralizada y builds reproducibles pineados a versiones específicas de los repositorios upstream de [blockchain-certificates](https://github.com/blockchain-certificates).

2. **Implementar el servicio de generación de certificados (cert-tools)**: Configurar la generación por lotes de certificados JSON-LD sin firmar, con plantillas personalizadas para la UNQ que incluyan campos académicos específicos y contenido de visualización HTML.

3. **Implementar el servicio de emisión y anclaje blockchain (cert-issuer)**: Configurar la firma y el anclaje de certificados en Ethereum Sepolia, resolviendo las incompatibilidades conocidas con versiones actuales de Python y web3.py, contribuyendo los parches al proyecto upstream, e implementando la generación automática de PDFs con código QR verificador.

4. **Implementar el servicio de verificación web (blockcerts-verifier)**: Desplegar el verificador web con un widget personalizado que permita configurar la red blockchain y el servicio DID-resolver, resolviendo las incompatibilidades de bundling y timing detectadas en la versión actual del componente.

5. **Implementar el servicio de resolución de identidades descentralizadas (did-resolver)**: Desarrollar un resolvedor `did:web` compatible con la especificación Universal Resolver, integrarlo con el verificador web, y analizar el flujo completo de resolución DID para documentar sus alcances y limitaciones.

6. **Proponer mejoras a la implementación del QR**: Evaluar una arquitectura alternativa donde el QR contenga un identificador corto en vez del certificado completo embebido, eliminando las limitaciones de tamaño actuales.

7. **Diseñar la integración con SIU Guaraní**: Proponer un formato de entrada JSON estructurado como alternativa al CSV roster, compatible con los datos de egresados que maneja SIU Guaraní, facilitando la integración programática con el pipeline de emisión.

8. **Implementar la integración con la Blockchain Federal Argentina (BFA)**: Extender `cert-issuer` y el verificador para soportar BFA como red de anclaje, aprovechando sus transacciones gratuitas y el marco institucional existente para títulos académicos.

9. **Preparar el despliegue en un entorno productivo**: Reemplazar certificados TLS autofirmados por certificados de una Autoridad Certificante reconocida, implementar gestión de secretos robusta en reemplazo de archivos `.env`, configurar dominios institucionales y elaborar una guía de despliegue para el equipo de sistemas de la UNQ.

---

## 3. Lugar de realización

El trabajo se realizará en el ámbito de la **Universidad Nacional de Quilmes** (UNQ), Departamento de Ciencia y Tecnología, en el contexto del proyecto de implementación de certificados académicos digitales con tecnología blockchain.

El desarrollo se llevará a cabo de forma remota utilizando infraestructura Docker. Las pruebas de anclaje blockchain se realizarán contra la red Ethereum Sepolia (testnet pública, sin costo) y, para la etapa de integración con BFA, contra la Blockchain Federal Argentina (red PoA con transacciones gratuitas).

---

## 4. Plan de trabajo

### Etapa 1: Diseño de arquitectura y containerización (Semanas 1-4)
- Análisis de los módulos upstream de Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `cert-verifier-js`) y sus dependencias.
- Diseño de la arquitectura Docker Compose con cuatro servicios, volúmenes compartidos y configuración centralizada por `.env`.
- Creación de los Dockerfiles para `cert-tools` y `cert-issuer`: clonado de repos upstream, instalación de dependencias Python, generación de `conf.ini` parametrizado.
- Creación del Dockerfile para `blockcerts-verifier`: clonado de repo upstream, build con Rollup, inyección de configuración (API key, DID resolver URL) mediante reemplazo de placeholders.
- Pinning de los Dockerfiles a commits específicos verificados para garantizar reproducibilidad.
- **Entregable**: Proyecto `cert-tools-unq-docker` con `docker-compose.yml` y Dockerfiles funcionales.

### Etapa 2: Servicio de generación de certificados — cert-tools (Semanas 5-6)
- Configuración de la plantilla de certificado con campos personalizados para la UNQ (`alumniOf`, `finalGrade`, `educationalCredentialAwarded`, `display.content`, `name`).
- Extensión del esquema `@context` con la definición de campos adicionales mediante inyección sed en build time.
- Pruebas de generación por lotes desde CSV roster.
- **Entregable**: Servicio `cert-tools` funcional generando certificados sin firmar con estructura UNQ.

### Etapa 3: Servicio de emisión blockchain — cert-issuer (Semanas 7-10)
- Configuración de `cert-issuer` para la red Ethereum Sepolia.
- Diagnóstico de incompatibilidades con web3.py 6+ y Python 3.x actual:
  - Parche en `connectors.py`: migración camelCase → snake_case + import `HexBytes` + wrapping de transacción.
  - Parche en `signer.py`: `rawTransaction` → `raw_transaction` (atributo en vez de acceso por dict).
- Pruebas de emisión: generación de árbol de Merkle, anclaje on-chain, inserción de `proof` en certificados.
- Envío de Pull Request upstream con los parches de compatibilidad.
- Desarrollo de `certs_to_pdf.py`: generación de PDFs con QR verificador (JSON → zlib → Base64 URL-safe → QR → HTML → PDF vía wkhtmltopdf).
- **Entregable**: Pipeline completo CSV → certificados firmados JSON + PDF con QR. PR upstream aceptado o en revisión.

### Etapa 4: Servicio de verificación web — blockcerts-verifier (Semanas 11-14)
- Despliegue del verificador web en contenedor Node.js 20.
- Resolución de incompatibilidad de bundling (`error: buffer$3 is not defined`): instalación de polyfill `buffer` + parche `preferBuiltins: false` en `rollup.dev.config.mjs`.
- Implementación de la decodificación de certificados desde QR en `index.html` (pako.js inflate).
- Configuración de `explorerAPIs` inicialmente para Etherscan con API key, manteniendo la solución extensible a otras redes.
- Resolución del problema de timing en la inyección de propiedades (src vs explorerAPIs) al componente LitElement (separación de ciclos con `requestAnimationFrame`).
- Pruebas end-to-end: emisión → PDF con QR → escaneo → verificación on-chain exitosa.
- **Entregable**: Verificador web funcional con verificación completa contra Ethereum Sepolia.

### Etapa 5: Servicio de resolución DID y análisis (Semanas 15-17)
- Desarrollo del servicio `did-resolver` (Express.js HTTPS, especificación Universal Resolver).
- Configuración de DID `did:web` para el emisor (publicación de `did.json` con clave pública).
- Integración del resolvedor con el verificador web.
- Trazado del flujo de resolución DID en `cert-verifier-js`: análisis de por qué la verificación no resuelve completamente la clave pública desde `did.json` y cae al issuer profile como fallback.
- Documentación técnica del análisis DID con diagnóstico y propuestas de mejora.
- **Entregable**: Servicio `did-resolver` funcional + informe técnico sobre resolución DID.

### Etapa 6: Propuestas de mejora — QR e integración SIU Guaraní (Semanas 18-21)
- Evaluación de arquitectura QR alternativa: identificador corto + servicio de consulta vs. certificado completo embebido.
- Prototipo de generación de QR con identificador corto y endpoint de consulta.
- Investigación de la arquitectura de SIU Guaraní y sus mecanismos de interoperabilidad.
- Diseño del esquema JSON para ingesta de certificados como alternativa al CSV roster, con mapeo de campos SIU Guaraní → Blockcerts.
- Prototipo de mecanismo de recepción de batch JSON.
- Documentación de ambas propuestas con especificaciones y ejemplos.
- **Entregable**: Documento de diseño QR mejorado + especificación de integración SIU Guaraní con esquema JSON + prototipos funcionales.

### Etapa 7: Integración con Blockchain Federal Argentina (Semanas 22-26)
- Investigación de la red BFA: arquitectura (Clique PoA, Geth nativo), chainId (`200941592`), endpoints RPC, block explorer (`bfaexplorer.com.ar`), proceso de registro y obtención de Ether.
- Implementación de los cambios en `cert-issuer` para soportar BFA: nuevo chain en `cert-core`, provider en `connectors.py`, netcode EIP-155 en `signer.py`, mapeo de network en `lds-merkle-proof-2019`.
- Configuración de `explorerAPIs` custom con `apiType: 'rpc'` apuntando al nodo BFA.
- Gestión de acceso a nodo RPC de BFA (contacto con BFA/SIU o despliegue de nodo transaccional propio).
- Pruebas de emisión y verificación de certificados contra la red BFA.
- **Entregable**: Sistema funcional emitiendo y verificando certificados en BFA.

### Etapa 8: Preparación para entorno productivo (Semanas 27-30)
- Reemplazo de certificados TLS autofirmados por certificados de Autoridad Certificante reconocida (Let's Encrypt u otra). Configuración de renovación automática.
- Evaluación e implementación de gestión de secretos: migración de archivos `.env` en texto plano a Docker Secrets, HashiCorp Vault u otro mecanismo adecuado para claves privadas, API keys y credenciales.
- Configuración de dominios institucionales UNQ para verificador y did-resolver.
- Documentación de requisitos de infraestructura productiva y guía de despliegue para el equipo de sistemas.
- **Entregable**: Configuración production-ready + guía de despliegue + documentación de infraestructura.

### Etapa 9: Documentación final y defensa (Semanas 31-34)
- Redacción del informe final del SCPI integrando toda la documentación técnica producida en cada etapa.
- Preparación del repositorio con documentación completa (README, AGENTS.md, comentarios en Dockerfiles).
- Preparación de la presentación/ponencia para la defensa.
- **Entregable**: Informe final SCPI completo + repositorio documentado + presentación.

---

## 5. Metodología

El trabajo seguirá una **metodología iterativa incremental** con las siguientes prácticas:

- **Desarrollo containerizado**: Todo el entorno se gestiona con Docker y docker-compose, garantizando reproducibilidad y aislamiento de dependencias. Cada servicio se implementa en su propio contenedor con un Dockerfile dedicado.
- **Control de versiones**: Uso de Git con branches por funcionalidad y commits descriptivos siguiendo convenciones de Conventional Commits.
- **Contribución upstream**: Los parches que resuelven bugs generales en los módulos de Blockcerts se proponen como Pull Requests a los repositorios de la organización `blockchain-certificates`, reduciendo la carga de mantenimiento local y contribuyendo a la comunidad.
- **Documentación continua**: Cada etapa produce documentación técnica (informes de análisis, especificaciones de diseño, documentación de parches) que alimenta el informe final.
- **Pruebas en testnet**: Todas las pruebas de anclaje blockchain se realizan contra Ethereum Sepolia (testnet pública, sin costo real).
- **Análisis de viabilidad**: La evaluación de BFA se basa en documentación pública, código fuente del núcleo BFA (GitLab público), análisis de compatibilidad EVM y pruebas de concepto cuando el acceso a nodo RPC esté disponible.
- **Pinning de dependencias**: Los Dockerfiles se pinean a commits específicos de los repositorios upstream para evitar rupturas por cambios no controlados.

---

## 6. Cronograma

| Semana | Etapa | Actividad | Entregable |
|--------|-------|-----------|------------|
| 1-4 | 1 | Diseño de arquitectura Docker Compose, creación de Dockerfiles, configuración .env, pinning de commits | Proyecto Docker con 4 servicios orquestados |
| 5-6 | 2 | Configuración cert-tools: plantilla UNQ, campos custom, @context, generación por lotes CSV | Servicio cert-tools funcional |
| 7-8 | 3a | Configuración cert-issuer para Sepolia, diagnóstico y parches web3.py (snake_case, HexBytes, rawTransaction) | cert-issuer funcional + PR upstream |
| 9-10 | 3b | Desarrollo certs_to_pdf.py: pipeline JSON → zlib → QR → HTML → PDF | PDFs con QR verificador |
| 11-12 | 4a | Despliegue verificador web, fix bundling (buffer polyfill), decodificación QR, configuración explorerAPIs | Verificador web operativo |
| 13-14 | 4b | Fix timing LitElement, pruebas end-to-end completas (emisión → QR → verificación on-chain) | Sistema end-to-end verificado en Sepolia |
| 15-17 | 5 | Desarrollo did-resolver, integración con verificador, análisis flujo DID en cert-verifier-js | Servicio did-resolver + informe técnico DID |
| 18-19 | 6a | Evaluación y prototipo de arquitectura QR mejorada (identificador corto + servicio consulta) | Documento diseño QR + prototipo |
| 20-21 | 6b | Investigación SIU Guaraní, diseño esquema JSON de integración, prototipo batch | Especificación integración SIU Guaraní + prototipo |
| 22-24 | 7a | Investigación BFA, implementación cambios cert-issuer para BFA (chain, provider, signer, mappings) | Soporte BFA en cert-issuer |
| 25-26 | 7b | Configuración verificador para BFA (explorerAPIs rpc), pruebas emisión/verificación en BFA | Sistema funcional en BFA |
| 27-28 | 8a | Certificados TLS reales (Let's Encrypt), dominios institucionales UNQ | Servicios con TLS válido |
| 29-30 | 8b | Gestión de secretos (Docker Secrets/Vault), guía de despliegue para sistemas UNQ | Configuración production-ready + guía |
| 31-32 | 9a | Redacción informe final SCPI | Borrador informe final |
| 33-34 | 9b | Revisión, preparación repositorio y defensa | Informe final + presentación |

**Duración total estimada**: 34 semanas (~306 horas a razón de ~9 horas semanales).
