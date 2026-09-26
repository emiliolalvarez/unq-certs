# Propuesta del Seminario de Capacitación Profesional en Informática

---

Bernal, `11` de `Junio` de 2026

Al Director de la Carrera de la Licenciatura en Informática
Departamento de Ciencia y Tecnología
Universidad Nacional de Quilmes
`Licenciada Denise Pari`

**Asunto:** Propuesta del Seminario de Capacitación Profesional de Informática

---

Me dirijo a Usted para presentar mi propuesta de SCPI de Licenciatura en Informática. El tema del trabajo es: **Implementación de un sistema de emisión y verificación de certificados académicos digitales basado en Blockcerts para la Universidad Nacional de Quilmes**, y será coordinado por ~~`Daniel Palazzo`~~ (por definir, ya que Leo Marina me comentaba que Daniel al no ser Licenciado no pude auspiciar de Director de tesis) .

Adjunto con esta nota la justificación y relevancia del tema seleccionado, los objetivos, el lugar donde se ha de realizar el mismo y el plan de trabajo, según el reglamento vigente.

Poseo aprobadas el `100%` de las materias del Ciclo Superior de la Carrera.

Sin otro particular saluda atentamente.

Emilio Luciano Álvarez.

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

Diseñar e implementar un sistema integrado de emisión y verificación de certificados académicos digitales para la Universidad Nacional de Quilmes en dos fases: (1) puesta en funcionamiento y estabilización del ecosistema Blockcerts original (upstream), y (2) reimplementación propia, basada en la arquitectura y necesidades de la UNQ, manteniendo compatibilidad con estándares Blockcerts/W3C VC y habilitando su futura integración con la Blockchain Federal Argentina.

### 2.2. Objetivos específicos

#### Fase 1 — Puesta en marcha del stack Blockcerts original

1. **Diseñar e implementar la arquitectura Docker del sistema**: Orquestar los cuatro servicios del ecosistema Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, `did-resolver`) mediante Docker Compose, con configuración centralizada y builds reproducibles sujetos a versiones específicas de los repositorios upstream de [blockchain-certificates](https://github.com/blockchain-certificates).

2. **Implementar el servicio de generación de certificados (cert-tools)**: Configurar la generación por lotes de certificados JSON-LD sin firmar, con plantillas personalizadas para la UNQ que incluyan campos académicos específicos y contenido de visualización HTML.

3. **Implementar el servicio de emisión y anclaje blockchain (cert-issuer)**: Configurar la firma y el anclaje de certificados en Ethereum Sepolia, resolviendo las incompatibilidades conocidas con versiones actuales de Python y web3.py, contribuyendo los parches al proyecto upstream, e implementando la generación automática de PDFs con código QR verificador.

4. **Implementar el servicio de verificación web (blockcerts-verifier)**: Desplegar el verificador web con un widget personalizado que permita configurar la red blockchain y el servicio DID-resolver, resolviendo las incompatibilidades de bundling y timing detectadas en la versión actual del componente.

5. **Implementar el servicio de resolución de identidades descentralizadas (did-resolver)**: Desarrollar un resolvedor `did:web` compatible con la especificación Universal Resolver, integrarlo con el verificador web, y analizar el flujo completo de resolución DID para documentar sus alcances y limitaciones.

#### Fase 2 — Reimplementación propia UNQ (baseline funcional institucional)

6. **Reimplementar `unq-cert-tools` (Python/FastAPI)**: construir el servicio de generación de certificados unsigned con plantillas UNQ, validación de estructura y API HTTP estable.

7. **Reimplementar `unq-cert-issuer` (Python/FastAPI)**: diseñar pipeline de emisión por etapas (hash, Merkle, firma, anclaje, proof), persistencia en MySQL y generación PDF con QR orientado a verificación por UID.

8. **Reimplementar `unq-cert-verifier` (Python/FastAPI + UI)**: implementar verificación por pasos con reporte detallado, resolución DID integrada y visualización de certificado/veredicto.

9. **Implementar `unq-cert-microsite` (nginx + SPA React)**: desarrollar front-end operativo para carga, listado, descarga y verificación, centralizando entrypoints y proxy inverso de servicios internos.

10. **Implementar `unq-cert-auth` (Python/FastAPI)**: agregar autenticación y autorización del microsite (login, sesión JWT en cookie, gestión de usuarios, bootstrap admin), con enforcement en backend y protección por `auth_request` en nginx.

11. **Implementar una TUI de configuración en Go**: desarrollar un asistente interactivo de configuración para generar `.env`, `shared/did/did.json` y `shared/did/issuer-profile.json`, reduciendo errores de configuración manual y estandarizando el onboarding operativo.

12. **Operativizar el stack integrado propio**: consolidar configuración, tests, documentación y despliegue reproducible del baseline UNQ como alternativa mantenible al stack upstream.

13. **Proponer mejoras a la implementación del QR**: Evaluar una arquitectura alternativa donde el QR contenga un identificador corto en vez del certificado completo embebido, eliminando las limitaciones de tamaño actuales.

14. **Diseñar la integración con SIU Guaraní**: Proponer un formato de entrada JSON estructurado como alternativa al CSV roster, compatible con los datos de egresados que maneja SIU Guaraní, facilitando la integración programática con el pipeline de emisión.

15. **Implementar la integración con la Blockchain Federal Argentina (BFA)**: Extender `cert-issuer` y el verificador para soportar BFA como red de anclaje, aprovechando sus transacciones gratuitas y el marco institucional existente para títulos académicos.

16. **Preparar el despliegue en un entorno productivo**: Reemplazar certificados TLS autofirmados por certificados de una Autoridad Certificante reconocida, implementar gestión de secretos robusta en reemplazo de archivos `.env`, configurar dominios institucionales y elaborar una guía de despliegue para el equipo de sistemas de la UNQ.

---

## 3. Lugar de realización

El trabajo se realizará en el ámbito de la **Universidad Nacional de Quilmes** (UNQ), Departamento de Ciencia y Tecnología, en el contexto del proyecto de implementación de certificados académicos digitales con tecnología blockchain.

El desarrollo se llevará a cabo de forma remota utilizando infraestructura Docker. Las pruebas de anclaje blockchain se realizarán contra la red Ethereum Sepolia (testnet pública, sin costo) y, para la etapa de integración con BFA, contra la Blockchain Federal Argentina (red PoA con transacciones gratuitas).

---

## 4. Plan de trabajo

El trabajo se organiza en dos fases consecutivas dentro del mismo cronograma:

- **Fase 1 (Semanas 1-14):** puesta en marcha, estabilización y validación del stack Blockcerts original.
- **Fase 2 (Semanas 15-34):** reimplementación propia UNQ, consolidación operativa y proyección institucional.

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

### Etapa 5: Reimplementación `unq-cert-tools` (Semanas 15-17)
- Diseño del servicio FastAPI para generación de certificados unsigned.
- Implementación de plantillas UNQ con placeholders y validaciones de entrada.
- Integración con cola de mensajería (RabbitMQ) para encolar los certificados unsigned; en el flujo operativo no se generan archivos físicos intermedios de certificados sin firmar.
- Pruebas de generación por lote y contrato API.
- **Entregable**: `unq-cert-tools` funcional y documentado.

### Etapa 6: Reimplementación `unq-cert-issuer` (Semanas 18-21)
- Diseño del pipeline de emisión por acciones (hash, Merkle, firma, broadcast, proofs).
- Integración con MySQL y RabbitMQ para persistencia y procesamiento.
- Generación de JSON firmado + PDF con QR basado en UID.
- **Entregable**: `unq-cert-issuer` funcional con pipeline de emisión completo.

### Etapa 7: Reimplementación `unq-cert-verifier` (Semanas 22-24)
- Implementación de runner de verificación por pasos con resultado detallado.
- Integración con did-resolver y consultas on-chain.
- UI de verificación y visualización de diploma.
- **Entregable**: `unq-cert-verifier` funcional con verificación integral.

### Etapa 8: Reimplementación `unq-cert-microsite` + `unq-cert-auth` (Semanas 25-27)
- Desarrollo del front-end de operación (carga, listado, descarga, verificación).
- Integración de `nginx` como gateway único y reverse proxy de servicios internos.
- Implementación de auth dedicada (`unq-cert-auth`): login, JWT cookie, gestión de usuarios, bootstrap admin.
- **Entregable**: Microsite operacional con autenticación y autorización integradas.

### Etapa 9: Implementación de TUI de configuración en Go (Semanas 28-29)
- Diseño de flujo interactivo para captura de variables de entorno y datos DID.
- Generación asistida de `.env`, `shared/did/did.json` y `shared/did/issuer-profile.json`.
- Soporte de build local y build en Docker para facilitar uso en distintos entornos.
- **Entregable**: ejecutable `setup` (TUI en Go) integrado al repositorio y documentado.

### Etapa 10: Integración y hardening del baseline propio (Semanas 30-31)
- Integración end-to-end del stack propio completo.
- Ajustes de salud, observabilidad mínima, pruebas de regresión funcional.
- Documentación técnica de arquitectura custom y decisiones de diseño.
- **Entregable**: baseline UNQ propio estable y reproducible.

### Etapa 11: Propuestas de mejora — QR e integración SIU Guaraní (Semanas 32-33)
- Evaluación de arquitectura QR alternativa: identificador corto + servicio de consulta vs. certificado completo embebido.
- Investigación de interoperabilidad SIU Guaraní y diseño de esquema JSON de integración.
- **Entregable**: Documento de diseño QR + especificación de integración SIU.

### Etapa 12: Integración con Blockchain Federal Argentina (BFA) (Semana 34)
- Adaptación del issuer/verifier para red BFA (chain, provider, explorer/rpc).
- Pruebas de emisión/verificación sobre entorno BFA disponible.
- **Entregable**: validación técnica de compatibilidad BFA sobre baseline custom.

### Etapa 13: Documentación final y defensa (Semanas 35-36)
- Consolidación del informe final SCPI.
- Preparación de presentación y evidencia técnica por fase.
- **Entregable**: informe final + presentación de defensa.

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

| Semana | Fase | Etapa | Actividad | Entregable |
|--------|------|-------|-----------|------------|
| 1-4 | Fase 1 (upstream) | 1 | Diseño de arquitectura Docker Compose, creación de Dockerfiles, configuración .env, pinning de commits | Proyecto Docker con 4 servicios orquestados |
| 5-6 | Fase 1 (upstream) | 2 | Configuración cert-tools: plantilla UNQ, campos custom, @context, generación por lotes CSV | Servicio cert-tools funcional |
| 7-10 | Fase 1 (upstream) | 3 | Configuración cert-issuer para Sepolia, diagnóstico/patches de compatibilidad, emisión + PDF QR | cert-issuer funcional + PR upstream |
| 11-14 | Fase 1 (upstream) | 4 | Despliegue verificador web, fixes de bundling/timing, pruebas end-to-end | Sistema end-to-end verificado en Sepolia |
| 15-17 | Fase 2 (propia UNQ) | 5 | Reimplementación `unq-cert-tools` (API, plantillas, validaciones, encolado RabbitMQ sin archivos unsigned intermedios, pruebas) | `unq-cert-tools` funcional |
| 18-21 | Fase 2 (propia UNQ) | 6 | Reimplementación `unq-cert-issuer` (pipeline, persistencia, QR/PDF) | `unq-cert-issuer` funcional |
| 22-24 | Fase 2 (propia UNQ) | 7 | Reimplementación `unq-cert-verifier` (runner, pasos, UI) | `unq-cert-verifier` funcional |
| 25-27 | Fase 2 (propia UNQ) | 8 | Reimplementación `unq-cert-microsite` + `unq-cert-auth` (proxy, UI, auth) | Microsite operacional con auth |
| 28-29 | Fase 2 (propia UNQ) | 9 | Implementación de TUI de configuración en Go (wizard + generación de archivos) | Ejecutable `setup` funcional |
| 30-31 | Fase 2 (propia UNQ) | 10 | Integración y hardening del baseline propio, documentación técnica | Baseline UNQ estable y reproducible |
| 32-33 | Fase 2 (propia UNQ) | 11 | Propuestas: QR de identificador corto + integración SIU (esquema JSON) | Documento de diseño + prototipo |
| 34 | Fase 2 (propia UNQ) | 12 | Integración técnica con BFA (issuer/verifier) y validación | Compatibilidad BFA validada |
| 35-36 | Fase 2 (propia UNQ) | 13 | Cierre: informe final y defensa | Informe final + presentación |

**Duración total estimada**: 36 semanas (~324 horas a razón de ~9 horas semanales).
