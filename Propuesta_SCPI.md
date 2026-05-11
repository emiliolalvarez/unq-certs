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

La UNQ ha manifestado interés en la emisión de certificados digitales verificables mediante blockchain. Los módulos del proyecto original Blockcerts proveen la funcionalidad base, pero requieren un trabajo significativo de integración, containerización, resolución de incompatibilidades y adaptación al contexto institucional de la universidad. El presente trabajo se propone desarrollar esa implementación completa, incluyendo una reimplementación propia de los servicios como microservicios modernos que eliminan la dependencia de parches sobre código fuente ajeno, y la incorporación de una capa de seguridad y mejoras de usabilidad orientadas a la adopción institucional.

---

## 2. Objetivos

### 2.1. Objetivo general

Diseñar e implementar un sistema integrado de emisión y verificación de certificados académicos digitales basado en el estándar Blockcerts para la Universidad Nacional de Quilmes, resolviendo las incompatibilidades de los módulos del proyecto original Blockcerts, containerizando el entorno completo mediante Docker, reimplementando los servicios como microservicios propios mantenibles, e incorporando mejoras de seguridad y usabilidad que habiliten su adopción institucional y su futura integración con la Blockchain Federal Argentina.

### 2.2. Objetivos específicos

1. **Diseñar e implementar la arquitectura Docker del sistema**: Orquestar los cuatro servicios del ecosistema Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `did-resolver`) mediante Docker Compose, con configuración centralizada y builds reproducibles pineados a versiones específicas de los repositorios del proyecto original Blockcerts ([blockchain-certificates](https://github.com/blockchain-certificates)).

2. **Implementar el servicio de generación de certificados (cert-tools)**: Configurar la generación por lotes de certificados JSON-LD sin firmar, con plantillas personalizadas para la UNQ que incluyan campos académicos específicos y contenido de visualización HTML.

3. **Implementar el servicio de emisión y anclaje blockchain (cert-issuer)**: Configurar la firma y el anclaje de certificados en Ethereum Sepolia, resolviendo las incompatibilidades conocidas con versiones actuales de Python y web3.py, contribuyendo los parches al proyecto original Blockcerts, e implementando la generación automática de PDFs con código QR verificador.

4. **Implementar el servicio de verificación web (blockcerts-verifier)**: Desplegar el verificador web con un widget personalizado que permita configurar la red blockchain y el servicio DID-resolver, resolviendo las incompatibilidades de bundling y timing detectadas en la versión actual del componente.

5. **Implementar el servicio de resolución de identidades descentralizadas (did-resolver)**: Desarrollar un resolvedor `did:web` compatible con la especificación Universal Resolver, integrarlo con el verificador web, y analizar el flujo completo de resolución DID para documentar sus alcances y limitaciones.

6. **Reimplementar los servicios del ecosistema Blockcerts como microservicios propios (unq-cert-\*)**: Desarrollar implementaciones limpias de los cuatro servicios usando FastAPI y arquitectura moderna, eliminando la dependencia de parches sobre código fuente ajeno. El pipeline asíncrono de emisión se implementa sobre RabbitMQ como cola de mensajes y MySQL como almacenamiento de certificados. Los certificados de salida son compatibles con el formato Blockcerts/W3C VC y verificables con el proyecto original Blockcerts.

7. **Implementar un microsite unificado y mejoras iterativas al sistema**: Desarrollar `unq-cert-microsite`, un reverse proxy nginx con React SPA como único punto de entrada para los usuarios. Incorporar mejoras iterativas al listado de certificados: paginación cursor-based, filtros de búsqueda por beneficiario, fecha y Merkle root, y acciones por fila (descarga del JSON del certificado, descarga del PDF, apertura del verificador con el certificado pre-cargado).

8. **Implementar una capa de seguridad sobre el microsite**: Proteger los flujos de emisión de certificados mediante autenticación OAuth2/OIDC, manteniendo la verificación como acceso público. Documentar el modelo de control de acceso e integración con el proveedor de identidad institucional.

9. **Proponer mejoras a la implementación del QR**: Evaluar una arquitectura alternativa donde el QR contenga un identificador corto en vez del certificado completo embebido, eliminando las limitaciones de tamaño actuales.

10. **Diseñar la integración con SIU Guaraní**: Proponer un formato de entrada JSON estructurado como alternativa al CSV roster, compatible con los datos de egresados que maneja SIU Guaraní, facilitando la integración programática con el pipeline de emisión.

11. **Implementar la integración con la Blockchain Federal Argentina (BFA)**: Extender `unq-cert-issuer` y el verificador para soportar BFA como red de anclaje, aprovechando sus transacciones gratuitas y el marco institucional existente para títulos académicos.

12. **Preparar el despliegue en un entorno productivo**: Reemplazar certificados TLS autofirmados por certificados de una Autoridad Certificante reconocida, implementar gestión de secretos robusta en reemplazo de archivos `.env`, configurar dominios institucionales y elaborar una guía de despliegue para el equipo de sistemas de la UNQ.

---

## 3. Lugar de realización

El trabajo se realizará en el ámbito de la **Universidad Nacional de Quilmes** (UNQ), Departamento de Ciencia y Tecnología, en el contexto del proyecto de implementación de certificados académicos digitales con tecnología blockchain.

El desarrollo se llevará a cabo de forma remota utilizando infraestructura Docker. Las pruebas de anclaje blockchain se realizarán contra la red Ethereum Sepolia (testnet pública, sin costo) y, para la etapa de integración con BFA, contra la Blockchain Federal Argentina (red PoA con transacciones gratuitas).

---

## 4. Plan de trabajo

### Etapa 1: Diseño de arquitectura y containerización (Semanas 1-4)
- Análisis de los módulos del proyecto original Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `cert-verifier-js`) y sus dependencias.
- Diseño de la arquitectura Docker Compose con cuatro servicios, volúmenes compartidos y configuración centralizada por `.env`.
- Creación de los Dockerfiles para `cert-tools` y `cert-issuer`: clonado de los repositorios del proyecto original Blockcerts, instalación de dependencias Python, generación de `conf.ini` parametrizado.
- Creación del Dockerfile para `blockcerts-verifier`: clonado del repositorio del proyecto original Blockcerts, build con Rollup, inyección de configuración (API key, DID resolver URL) mediante reemplazo de placeholders.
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
- Envío de Pull Request al proyecto original Blockcerts con los parches de compatibilidad.
- Desarrollo de `certs_to_pdf.py`: generación de PDFs con QR verificador (JSON → zlib → Base64 URL-safe → QR → HTML → PDF vía wkhtmltopdf).
- **Entregable**: Pipeline completo CSV → certificados firmados JSON + PDF con QR. PR al proyecto original aceptado o en revisión.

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

### Etapa 6: Reimplementación de servicios propios — unq-cert-* (Semanas 18-27)

Una vez completada la integración con el proyecto original Blockcerts (Etapas 1-5), se identificó que mantener parches sobre repositorios ajenos introduce deuda técnica: cada actualización del proyecto original puede romper los parches, y la lógica de negocio queda acoplada a código legacy difícil de extender. Se decide reimplementar los cuatro servicios como microservicios propios usando FastAPI y arquitectura moderna, conservando estrictamente la compatibilidad con el formato de certificados Blockcerts/W3C VC, de modo que los certificados emitidos por el nuevo pipeline sean verificables tanto por el verificador propio como por el `blockcerts-verifier` original.

#### Etapa 6a: unq-cert-tools (Semanas 18-20)
- Reimplementación del servicio de generación de certificados como API REST (FastAPI + Python 3.11).
- Gestión de plantillas JSON-LD: `GET /v1/templates`, `GET /v1/templates/{name}`.
- Endpoint de emisión por lotes: recibe CSV roster, genera certificados unsigned, los encola en RabbitMQ.
- Interfaz web de carga de CSV servida como SPA React (migrada en Etapa 7 al microsite).
- **Entregable**: Servicio `unq-cert-tools` con API funcional y pipeline de generación sin dependencias del proyecto original Blockcerts.

#### Etapa 6b: unq-cert-issuer (Semanas 21-25)
- Reimplementación del pipeline de emisión como servicio asíncrono basado en cola RabbitMQ.
- Implementación del algoritmo de árbol de Merkle y anclaje on-chain en Ethereum Sepolia, sin dependencia del código fuente original de `cert-issuer`.
- Almacenamiento de certificados emitidos en MySQL: `id`, `created_at`, `merkle_root`, `tx_hash`, `body` (JSON), `chain_type`.
- Generación de PDFs con código QR verificador mediante el mismo esquema de codificación (zlib + Base64 URL-safe).
- API de consulta: `GET /v1/microsite/certificates` con paginación cursor-based y `GET /v1/microsite/certificates/{id}`.
- Los certificados firmados son compatibles con el formato `MerkleProof2019 / DataIntegrityProof` y verificables por el `blockcerts-verifier` del proyecto original Blockcerts.
- **Entregable**: Servicio `unq-cert-issuer` con pipeline completo y API REST de consulta.

#### Etapa 6c: unq-cert-verifier y unq-did-resolver (Semanas 26-27)
- Reimplementación del verificador web como servicio propio (FastAPI + Jinja2) con pipeline de verificación modular: estructura JSON-LD, prueba Merkle, transacción on-chain, resolución DID.
- Reimplementación del resolver DID como microservicio Python, manteniendo compatibilidad con la especificación Universal Resolver.
- **Entregable**: Servicios `unq-cert-verifier` y `unq-did-resolver` propios, independientes del ecosistema Node.js del proyecto original Blockcerts.

### Etapa 7: Microsite unificado y mejoras iterativas (Semanas 28-32)

#### Etapa 7a: unq-cert-microsite (Semanas 28-29)
- Extracción de las interfaces de usuario de los backends a un servicio dedicado: `unq-cert-microsite` (nginx + React SPA).
- nginx actúa como reverse proxy: `/v1/templates*` y `/v1/certificates/batch` → `unq-cert-tools`; `/v1/microsite*` → `unq-cert-issuer`. Fallback SPA para React Router.
- Dos páginas: `/upload` (carga de CSV y emisión de lotes) y `/certificates` (listado de certificados emitidos).
- Los backends quedan como APIs puras sin responsabilidades de UI.
- **Entregable**: Servicio `unq-cert-microsite` operativo como único punto de entrada para los usuarios.

#### Etapa 7b: Mejoras iterativas al listado de certificados (Semanas 30-32)
- Filtros de búsqueda: nombre de beneficiario (coincidencia parcial sobre `credentialSubject.name`), rango de fechas de emisión, prefijo de Merkle root.
- Iconos de acción por fila: descarga del JSON del certificado directamente desde la base de datos, descarga del PDF desde el filesystem del issuer, apertura del verificador con el certificado pre-cargado mediante deep-link `?cert=` (codificación zlib + Base64 URL-safe).
- Backend: nuevos endpoints `GET /v1/microsite/certificates/{id}/json`, `GET /v1/microsite/certificates/{id}/pdf`, `GET /v1/microsite/certificates/{id}/verify-url`.
- **Entregable**: Microsite con listado filtrable y acciones de descarga y verificación por certificado.

### Etapa 8: Capa de seguridad (Semanas 33-35)
- Evaluación de mecanismos de autenticación y autorización adecuados para el contexto institucional: OAuth2/OIDC con JWT, integración con proveedor de identidad de la UNQ.
- Implementación del flujo de autenticación en `unq-cert-microsite`: protección de los endpoints de carga de CSV y emisión de lotes; la verificación de certificados permanece de acceso público.
- Configuración de refresh tokens, gestión de sesiones y revocación.
- Documentación del modelo de control de acceso y guía de integración con el proveedor de identidad institucional.
- **Entregable**: Microsite con autenticación funcional + modelo de acceso documentado.

### Etapa 9: Propuestas de mejora — QR e integración SIU Guaraní (Semanas 36-39)
- Evaluación de arquitectura QR alternativa: identificador corto + servicio de consulta vs. certificado completo embebido.
- Prototipo de generación de QR con identificador corto y endpoint de consulta.
- Investigación de la arquitectura de SIU Guaraní y sus mecanismos de interoperabilidad.
- Diseño del esquema JSON para ingesta de certificados como alternativa al CSV roster, con mapeo de campos SIU Guaraní → Blockcerts.
- Prototipo de mecanismo de recepción de batch JSON.
- Documentación de ambas propuestas con especificaciones y ejemplos.
- **Entregable**: Documento de diseño QR mejorado + especificación de integración SIU Guaraní con esquema JSON + prototipos funcionales.

### Etapa 10: Integración con Blockchain Federal Argentina (Semanas 40-44)
- Investigación de la red BFA: arquitectura (Clique PoA, Geth nativo), chainId, endpoints RPC, BFA block explorer, proceso de registro y obtención de Ether.
- Implementación del soporte BFA en `unq-cert-issuer`: nuevo chain configurable, provider Web3, netcode EIP-155, mapeo de network en la prueba `MerkleProof2019`.
- Configuración del verificador para BFA: `explorerAPIs` con `apiType: 'rpc'` apuntando al nodo BFA.
- Gestión de acceso a nodo RPC de BFA (contacto con BFA/SIU o despliegue de nodo transaccional propio).
- Pruebas de emisión y verificación de certificados contra la red BFA.
- **Entregable**: Sistema funcional emitiendo y verificando certificados en BFA.

### Etapa 11: Preparación para entorno productivo (Semanas 45-48)
- Reemplazo de certificados TLS autofirmados por certificados de Autoridad Certificante reconocida (Let's Encrypt u otra). Configuración de renovación automática.
- Evaluación e implementación de gestión de secretos: migración de archivos `.env` en texto plano a Docker Secrets, HashiCorp Vault u otro mecanismo adecuado para claves privadas, API keys y credenciales.
- Configuración de dominios institucionales UNQ para verificador y did-resolver.
- Documentación de requisitos de infraestructura productiva y guía de despliegue para el equipo de sistemas.
- **Entregable**: Configuración production-ready + guía de despliegue + documentación de infraestructura.

### Etapa 12: Documentación final y defensa (Semanas 49-52)
- Redacción del informe final del SCPI integrando toda la documentación técnica producida en cada etapa.
- Preparación del repositorio con documentación completa (README, AGENTS.md, comentarios en Dockerfiles).
- Preparación de la presentación/ponencia para la defensa.
- **Entregable**: Informe final SCPI completo + repositorio documentado + presentación.

---

## 5. Metodología

El trabajo seguirá una **metodología iterativa incremental** con las siguientes prácticas:

- **Desarrollo containerizado**: Todo el entorno se gestiona con Docker y docker-compose, garantizando reproducibilidad y aislamiento de dependencias. Cada servicio se implementa en su propio contenedor con un Dockerfile dedicado.
- **Control de versiones**: Uso de Git con branches por funcionalidad y commits descriptivos siguiendo convenciones de Conventional Commits.
- **Contribución al proyecto original Blockcerts**: Los parches que resuelven bugs generales en los módulos de Blockcerts se proponen como Pull Requests a los repositorios de la organización `blockchain-certificates`, reduciendo la carga de mantenimiento local y contribuyendo a la comunidad.
- **Documentación continua**: Cada etapa produce documentación técnica (informes de análisis, especificaciones de diseño, documentación de parches) que alimenta el informe final.
- **Pruebas en testnet**: Todas las pruebas de anclaje blockchain se realizan contra Ethereum Sepolia (testnet pública, sin costo real).
- **Análisis de viabilidad**: La evaluación de BFA se basa en documentación pública, código fuente del núcleo BFA (GitLab público), análisis de compatibilidad EVM y pruebas de concepto cuando el acceso a nodo RPC esté disponible.
- **Pinning de dependencias**: Los Dockerfiles se pinean a commits específicos de los repositorios del proyecto original Blockcerts para evitar rupturas por cambios no controlados.

---

## 6. Cronograma

| Semana | Etapa | Actividad | Entregable |
|--------|-------|-----------|------------|
| 1-4 | 1 | Diseño de arquitectura Docker Compose, creación de Dockerfiles, configuración .env, pinning de commits | Proyecto Docker con 4 servicios orquestados |
| 5-6 | 2 | Configuración cert-tools: plantilla UNQ, campos custom, @context, generación por lotes CSV | Servicio cert-tools funcional |
| 7-8 | 3a | Configuración cert-issuer para Sepolia, diagnóstico y parches web3.py (snake_case, HexBytes, rawTransaction) | cert-issuer funcional + PR al proyecto original |
| 9-10 | 3b | Desarrollo certs_to_pdf.py: pipeline JSON → zlib → QR → HTML → PDF | PDFs con QR verificador |
| 11-12 | 4a | Despliegue verificador web, fix bundling (buffer polyfill), decodificación QR, configuración explorerAPIs | Verificador web operativo |
| 13-14 | 4b | Fix timing LitElement, pruebas end-to-end completas (emisión → QR → verificación on-chain) | Sistema end-to-end verificado en Sepolia |
| 15-17 | 5 | Desarrollo did-resolver, integración con verificador, análisis flujo DID en cert-verifier-js | Servicio did-resolver + informe técnico DID |
| 18-20 | 6a | Reimplementación unq-cert-tools: API REST FastAPI, gestión de plantillas, encolado RabbitMQ | Servicio unq-cert-tools sin dependencias del proyecto original |
| 21-25 | 6b | Reimplementación unq-cert-issuer: pipeline async, árbol Merkle, anclaje Sepolia, MySQL, PDF/QR | Pipeline completo con certs Blockcerts-compatibles |
| 26-27 | 6c | Reimplementación unq-cert-verifier y unq-did-resolver como microservicios Python propios | Verificador y resolver independientes del ecosistema Node.js |
| 28-29 | 7a | Desarrollo unq-cert-microsite: nginx reverse proxy + React SPA, extracción UI de backends | Microsite operativo como punto de entrada unificado |
| 30-32 | 7b | Mejoras al listado de certificados: filtros, descarga JSON/PDF, acción de verificación directa | Listado filtrable con acciones por certificado |
| 33-35 | 8 | Capa de seguridad OAuth2/OIDC: autenticación en microsite, protección de endpoints de emisión | Microsite con autenticación + modelo de acceso documentado |
| 36-39 | 9 | Propuesta QR mejorado (id corto + consulta) + integración SIU Guaraní (esquema JSON + prototipo batch) | Documento diseño QR + especificación SIU Guaraní + prototipos |
| 40-42 | 10a | Investigación BFA, implementación soporte BFA en unq-cert-issuer (chain, provider, EIP-155) | Soporte BFA en unq-cert-issuer |
| 43-44 | 10b | Configuración verificador para BFA (explorerAPIs rpc), pruebas emisión/verificación en BFA | Sistema funcional en BFA |
| 45-46 | 11a | Certificados TLS reales (Let's Encrypt), dominios institucionales UNQ | Servicios con TLS válido |
| 47-48 | 11b | Gestión de secretos (Docker Secrets/Vault), guía de despliegue para sistemas UNQ | Configuración production-ready + guía |
| 49-50 | 12a | Redacción informe final SCPI | Borrador informe final |
| 51-52 | 12b | Revisión, preparación repositorio y defensa | Informe final + presentación |

**Duración total estimada**: 52 semanas (~468 horas a razón de ~9 horas semanales).
