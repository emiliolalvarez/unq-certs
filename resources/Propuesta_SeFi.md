# Propuesta de Seminario Final de la Licenciatura en Informática

> Presentación conforme al Reglamento del Seminario Final de la Carrera Licenciatura en Informática, RCDCyT 228/17 (Universidad Nacional de Quilmes). La nota corresponde al Anexo I y el plan de trabajo al Anexo II del citado reglamento.

---

## Parte 1 — Nota de elevación (Anexo I)

Bernal, `<día>` de `<mes>` de `<año>`

Al Director de la Carrera de la Licenciatura en Informática\
Departamento de Ciencia y Tecnología\
Universidad Nacional de Quilmes\
Licenciada Denise Pari

**Asunto:** Propuesta de Seminario Final

Me dirijo a Usted para presentar mi propuesta de Seminario Final de la Licenciatura en Informática. El tema del trabajo es: **UNQ-Cert: diseño e implementación de un sistema de emisión, verificación y revocación de credenciales académicas digitales verificables (W3C Verifiable Credentials / Blockcerts v3) con anclaje en Blockchain Federal Argentina para la Universidad Nacional de Quilmes**, será dirigido por el Licenciado Pablo Mosquella y codirigido por Daniel Palazzo, ambos docentes de la Universidad Nacional de Quilmes.

El trabajo se encuadra en la modalidad **B** prevista en el Artículo 6 del reglamento: proyecto de desarrollo de un producto de software. Se desarrollará en forma individual, conforme al Artículo 7.

Adjunto con esta nota la justificación y relevancia del tema seleccionado, los objetivos del seminario, el lugar donde se propone el mismo, el plan de trabajo, las licencias con las que se pretende publicar el trabajo y su cronograma, así como las fuentes iniciales de información y referencia, según el reglamento vigente.

Poseo aprobadas el 100% de las materias del Ciclo Superior de la Carrera (se adjunta certificado analítico), superando el mínimo del 50% requerido por el Artículo 5.

Sin otro particular saluda atentamente.

`<Firma>`

Emilio Luciano Álvarez\
DNI 29.381.088\
emiliolalvarez@gmail.com

`<Firma y aclaración Director>`

`<Firma y aclaración Codirector>`

---

## Parte 2 — Plan de trabajo (Anexo II)

### 1. Título del trabajo

**UNQ-Cert: diseño e implementación de un sistema de emisión, verificación y revocación de credenciales académicas digitales verificables (W3C Verifiable Credentials / Blockcerts v3) con anclaje en Blockchain Federal Argentina para la Universidad Nacional de Quilmes.**

### 2. Estudiante

Emilio Luciano Álvarez — DNI 29.381.088.

Trabajo individual, conforme al Artículo 7 del reglamento.

### 3. Director

Pablo Mosquella — docente de la carrera de Licenciatura en Informática de la Universidad Nacional de Quilmes.

### 4. Codirector

Daniel Palazzo — docente de la carrera de Licenciatura en Informática de la Universidad Nacional de Quilmes.

Se propone la codirección por complementariedad disciplinar: el Codirector aporta el conocimiento del dominio institucional de emisión de credenciales de la Universidad y de la infraestructura sobre la que el sistema debe integrarse.

### 5. Lugar donde se realizará el trabajo

El trabajo se realizará en el ámbito de la **Universidad Nacional de Quilmes**, Departamento de Ciencia y Tecnología, en el contexto del proyecto de implementación de certificados académicos digitales con tecnología blockchain. El desarrollo se llevará a cabo de forma remota.

### 6. Problema y justificación

#### 6.a. Preguntas de desarrollo

El trabajo se organiza alrededor de las siguientes preguntas:

1. ¿Es posible poner en funcionamiento el ecosistema Blockcerts original sobre versiones actuales de sus dependencias, y completar con él un flujo íntegro de generación, emisión y verificación de una credencial académica?
2. A los efectos de este trabajo, se entenderá por «mantenimiento de módulos/componentes de terceros parcheados» la estrategia de mantener bifurcaciones de proyectos de software de terceros sobre las cuales se aplican modificaciones puntuales al código fuente para corregir incompatibilidades, incorporar adecuaciones funcionales o satisfacer requerimientos específicos, sin que dichos cambios necesariamente formen parte del desarrollo original.

   Una vez analizados en profundidad los requerimientos y mecanismos de implementación del estándar, ¿qué alternativa ofrece mayores ventajas en términos de sostenibilidad técnica, mantenibilidad y evolución tecnológica para la Universidad: mantener componentes de terceros mediante adecuaciones puntuales sobre su implementación original, o desarrollar una solución propia compatible con dicho estándar?
3. ¿Puede una implementación propia producir credenciales **interoperables**, es decir, verificables por herramientas Blockcerts de terceros, y verificar credenciales emitidas por terceros?
4. ¿Cómo debe estructurarse la **revocación** de una credencial ya anclada de forma inmutable en una blockchain, sin comprometer la privacidad de los titulares ni requerir una nueva transacción por cada revocación?
5. ¿Es la **Blockchain Federal Argentina** una red de anclaje viable para credenciales académicas emitidas por una universidad pública, frente a alternativas como Ethereum?
6. ¿Es viable diseñar e implementar un sistema de esta complejidad apoyándose en agentes de inteligencia artificial, delegando en ellos la generación repetitiva de código y de casos de prueba, mientras las decisiones de diseño y las instrucciones que guían esa generación permanecen a cargo del desarrollador?

#### 6.b. Justificación

La emisión de títulos y certificados académicos en formato papel enfrenta problemas crecientes de verificabilidad, costos de gestión y tiempos de emisión. La verificación tradicional obliga a que un tercero —un empleador, otra universidad, un organismo público— contacte a la institución emisora y espere una respuesta manual. En un contexto donde la movilidad académica y laboral demanda mecanismos ágiles de validación de credenciales, las universidades necesitan sistemas que permitan emitir certificados verificables de forma independiente, sin depender de una autoridad central de consulta.

Este trabajo es relevante porque aborda un problema real de la propia Universidad Nacional de Quilmes, utilizando estándares internacionales de interoperabilidad (W3C Verifiable Credentials, Decentralized Identifiers) en lugar de una solución propietaria o ad hoc. Un certificado emitido bajo estos estándares puede ser verificado por cualquier herramienta compatible, hoy y en el futuro, con independencia de la continuidad del sistema que lo emitió.

La implementación propuesta habilita además la integración con la **Blockchain Federal Argentina (BFA)**, una red Ethereum operada por instituciones públicas argentinas que aprovisiona el gas a las entidades registradas, de modo que operar en ella no exige adquirir criptomoneda, y donde el Ministerio de Educación y el SIU ya participan y que cuenta con un caso de uso documentado de Títulos Académicos. Esto sitúa el desarrollo dentro de una infraestructura pública nacional, en lugar de depender de una red comercial con costos de transacción variables.

Por último, el desarrollo de una implementación propia —en lugar del mantenimiento de forks parcheados— deja a la Universidad en control del ciclo de vida del sistema: puede evolucionarlo, auditarlo y adaptarlo a sus procesos administrativos sin depender del ritmo de mantenimiento de proyectos externos.

#### 6.c. Contexto del problema

**Blockcerts** es un estándar abierto, mantenido por la organización *blockchain-certificates*, que permite emitir credenciales digitales alineadas con el modelo **W3C Verifiable Credentials**. El certificado se ancla criptográficamente en una blockchain, de modo que cualquier tercero puede verificar su autenticidad sin contactar a la universidad emisora. Blockcerts utiliza un esquema de firma basado en árboles de Merkle (`MerkleProof2019` / `DataIntegrityProof`) y soporta identificadores descentralizados (`did:web`) como método de verificación.

El ecosistema Blockcerts se compone de varios módulos independientes:

- **cert-tools** (Python): genera certificados JSON-LD sin firmar a partir de una plantilla y un listado de destinatarios en CSV.
- **cert-issuer** (Python): construye un árbol de Merkle con los hashes de los certificados, ancla la raíz en una blockchain Ethereum y genera los certificados firmados con la prueba criptográfica.
- **blockcerts-verifier** (JavaScript / Web Components): interfaz web de verificación.
- **cert-verifier-js** (JavaScript): biblioteca de verificación utilizada por el verificador web.

Estos módulos no están diseñados para funcionar como un sistema integrado listo para usar. Cada uno tiene sus propias dependencias, configuración y requisitos de entorno, y presentan incompatibilidades con versiones actuales de sus dependencias. No existe entre ellos una capa de operación institucional: no hay autenticación, ni gestión de usuarios, ni panel administrativo, ni persistencia de lo emitido, ni envío de la credencial al titular. Tampoco hay una implementación del mecanismo de revocación: el estándar especifica el protocolo y el formato de la lista de estado, pero deja su implementación —la asignación de posiciones, la persistencia del estado y la publicación de la lista— enteramente a cargo de quien lo adopte.

El presente trabajo parte de esa situación en dos movimientos. Primero se pone en funcionamiento el ecosistema original, resolviendo sus incompatibilidades, para comprender el estándar desde la implementación de referencia y validar el flujo completo de extremo a extremo. Luego, con ese conocimiento, se desarrolla una implementación propia y homogénea para la UNQ que conserva la compatibilidad con el estándar y agrega la capa de operación institucional que el ecosistema original no provee.

### 7. Marco conceptual

#### 7.1. Credenciales verificables (W3C Verifiable Credentials)

El **Verifiable Credentials Data Model** del W3C define un modelo de datos para expresar credenciales digitales de manera criptográficamente verificable, respetuosa de la privacidad y legible por máquinas. Establece tres roles: el *emisor*, que afirma algo sobre un sujeto; el *titular*, que posee la credencial; y el *verificador*, que comprueba su validez. Una credencial verificable es un documento JSON-LD que contiene, como mínimo, un contexto semántico, un tipo, un emisor, un sujeto y una prueba criptográfica.

#### 7.2. Identificadores descentralizados (DID) y el método `did:web`

Un **Decentralized Identifier** es un identificador que su controlador puede crear y gestionar sin registrarlo ante una autoridad central. Resolverlo produce un **DID Document**, que publica las claves públicas y los métodos de verificación asociados. El método **`did:web`** ancla el identificador en un nombre de dominio, de modo que resolverlo consiste en descargar un documento publicado bajo ese dominio. Para una universidad resulta particularmente adecuado: el control del dominio institucional es precisamente lo que acredita la identidad del emisor.

#### 7.3. Canonicalización RDF e integridad documental

Para que el hash de una credencial JSON-LD sea reproducible, el documento debe transformarse previamente a una forma canónica, independiente del orden de las claves y de las variaciones de serialización. El algoritmo **URDNA2015** cumple esa función: produce una representación normalizada del grafo RDF sobre la cual se calcula el hash. Cualquier alteración posterior del documento produce un hash distinto y la verificación falla.

#### 7.4. Blockcerts v3, árboles de Merkle y anclaje por lotes

Blockcerts v3 es un perfil de las credenciales verificables del W3C que especifica cómo anclar la prueba criptográfica en una blockchain, de modo que un verificador pueda reconstruir esa vinculación de forma autónoma, sin consultar al emisor.

El anclaje se apoya en un **árbol de Merkle**, que permite comprometer un conjunto de documentos en un único valor —la raíz— de modo que se pueda demostrar la pertenencia de cualquier documento individual sin revelar los demás. Blockcerts aprovecha esta propiedad para emitir por lotes: se calcula el hash de cada certificado, se construye el árbol y **solo la raíz** se escribe en la blockchain. Cada certificado lleva luego su propio camino de inclusión. Así, emitir mil credenciales cuesta una sola transacción, y ningún dato personal queda escrito en la cadena.

#### 7.5. Revocación mediante `StatusList2021`

El anclaje en blockchain es inmutable por diseño, lo que plantea un problema: una credencial emitida por error o posteriormente invalidada no puede "borrarse". La especificación **StatusList2021** lo resuelve mediante una indirección: el estado vigente no se escribe en la cadena, sino que se consulta en una lista externa donde cada credencial ocupa una posición asignada al emitirse.

El punto conceptualmente relevante es **qué queda anclado y qué permanece mutable**. Lo que se incorpora al certificado antes de firmarlo —y por lo tanto queda anclado— es el vínculo con su casilla de estado: la lista que le corresponde y la posición que ocupa en ella. Ese vínculo resulta tan inalterable como el certificado mismo, ni siquiera por el emisor. Lo único mutable es el estado en sí, que se gestiona fuera de la cadena; revocar no requiere una nueva transacción ni reemitir el certificado. El mecanismo preserva además la privacidad del titular: como el verificador descarga la lista completa y consulta localmente, el emisor no puede saber qué credencial se está verificando.

#### 7.6. Blockchain Federal Argentina

La **BFA** es una plataforma abierta y federal, compatible con la máquina virtual de Ethereum, operada por un conjunto de instituciones públicas y privadas argentinas mediante un consenso *Proof of Authority*. Por ser una red Ethereum, sus transacciones consumen gas como en cualquier otra; la diferencia está en que la red **aprovisiona ese gas a las entidades registradas** en lugar de exigir que se adquiera en un mercado. Para un organismo público eso elimina el costo de adquisición y la dependencia de la cotización de una criptomoneda, lo que la hace apropiada para el registro sostenido de credenciales. Su compatibilidad EVM permite reutilizar el mismo esquema de anclaje diseñado para Ethereum.

### 8. Objetivos

#### 8.1. Objetivo general

Diseñar e implementar un sistema integrado de emisión, verificación y revocación de credenciales académicas digitales para la Universidad Nacional de Quilmes, en dos fases: (1) puesta en funcionamiento y estabilización del ecosistema Blockcerts original, y (2) desarrollo de una implementación propia, basada en la arquitectura y las necesidades de la UNQ, que conserve la compatibilidad con los estándares Blockcerts y W3C Verifiable Credentials y utilice la Blockchain Federal Argentina como red de anclaje.

#### 8.2. Objetivos específicos — Fase 1: puesta en marcha del ecosistema Blockcerts original

1. **Diseñar e implementar la arquitectura containerizada del sistema**: orquestar los servicios del ecosistema Blockcerts (`cert-tools`, `cert-issuer`, `blockcerts-verifier`, resolvedor DID) mediante Docker Compose, con configuración centralizada y builds reproducibles fijados a versiones específicas de los repositorios upstream.

2. **Poner en funcionamiento el servicio de generación de certificados**: configurar la generación por lotes de certificados JSON-LD sin firmar, con plantillas propias de la UNQ que incluyan campos académicos específicos y contenido de visualización.

3. **Poner en funcionamiento el servicio de emisión y anclaje**: configurar la firma y el anclaje de certificados en Ethereum Sepolia, resolviendo las incompatibilidades —ya conocidas por la comunidad— con versiones actuales de Python y web3.py, y contribuyendo los parches al proyecto upstream mediante Pull Request.

4. **Poner en funcionamiento el verificador web**: desplegar el verificador con un widget configurable para la red blockchain de Ethereum, haciendo posible la verificación en la red de pruebas Sepolia, y soportando además la verificación vía resolución DID web.

5. **Implementar un resolvedor de identidades descentralizadas**: desarrollar un resolvedor `did:web` compatible con la especificación Universal Resolver, integrarlo con el verificador web y documentar los alcances y limitaciones del flujo completo de resolución.

#### 8.3. Objetivos específicos — Fase 2: implementación propia UNQ-Cert

6. **Implementar `unq-cert-tools`**: servicio de generación de certificados sin firmar a partir de plantillas institucionales, con validación estructural contra el esquema Blockcerts v3 y encolado para procesamiento asíncrono.

7. **Implementar `unq-cert-issuer`**: servicio de emisión que canonicaliza y hashea los certificados, construye el árbol de Merkle, ancla su raíz en la blockchain, genera las pruebas individuales de inclusión, persiste lo emitido y produce el PDF del diploma.

8. **Implementar `unq-cert-verifier`**: servicio de verificación que evalúa cada garantía del certificado —integridad, inclusión en el lote, anclaje on-chain, identidad del emisor, estado de revocación y vigencia temporal— y produce un diagnóstico completo en una sola pasada, en lugar de detenerse en el primer error.

9. **Implementar `unq-cert-microsite` y `unq-cert-auth`**: portal web de operación como punto de entrada único del sistema, con autenticación, gestión de usuarios y control de acceso a las funciones administrativas.

10. **Implementar un asistente de configuración**: herramienta interactiva que genere de forma guiada la configuración del sistema y los documentos de identidad del emisor, reduciendo los errores de configuración manual y estandarizando la puesta en marcha.

11. **Implementar la revocación mediante `StatusList2021`**: asignación de una posición de estado a cada certificado en el momento de la emisión, gestión del estado fuera de la cadena y verificación del mismo como parte del proceso de verificación.

12. **Implementar `unq-cert-email`**: servicio de envío de las credenciales a sus titulares, con gestión de cuentas de correo institucionales y credenciales protegidas.

13. **Validar el anclaje en la Blockchain Federal Argentina**: adaptar la emisión y la verificación a la red BFA y validar sobre ella el flujo completo, contrastando costo, latencia de confirmación y disponibilidad de consulta frente a Ethereum.

14. **Preparar el despliegue en un entorno productivo**: certificados TLS de una Autoridad Certificante reconocida, gestión de secretos, dominios institucionales y guía de despliegue para el equipo de sistemas de la Universidad.

### 9. Hipótesis

**H1 — Independencia sin pérdida de interoperabilidad.** Es posible desarrollar una implementación propia y homogénea del estándar Blockcerts v3 que no reutilice el código de los módulos upstream y que, sin embargo, produzca credenciales verificables por herramientas Blockcerts de terceros.
*Criterio de contrastación:* un certificado emitido por `unq-cert-issuer` debe superar la verificación de `cert-verifier-js` / `blockcerts-verifier` (los módulos de referencia puestos en marcha en la Fase 1), y el verificador propio debe validar correctamente certificados emitidos por el `cert-issuer` original.

**H2 — Viabilidad de BFA como red de anclaje académico.** La Blockchain Federal Argentina es una red de anclaje técnicamente viable para credenciales académicas emitidas por una universidad pública, equivalente en garantías a una red Ethereum pública para este caso de uso, y sin costo de adquisición de gas para la institución emisora.
*Criterio de contrastación:* completar el ciclo de emisión, anclaje, consulta on-chain y verificación de un lote de certificados sobre BFA, y documentar comparativamente el gas consumido y su costo de adquisición, la latencia de confirmación y la disponibilidad de consulta frente a Ethereum Sepolia.

**H3 — Viabilidad del desarrollo asistido por agentes bajo dirección del desarrollador.** Es posible construir y mantener un sistema de esta complejidad delegando en agentes de inteligencia artificial la generación repetitiva de código y de casos de prueba, siempre que las decisiones de diseño permanezcan a cargo del desarrollador y queden registradas en una especificación previa a la implementación.
*Criterio de contrastación:* cada cambio estructural debe quedar registrado en un artefacto de especificación previo a su implementación, verificable contra el código resultante; y cada servicio debe conservar una batería de pruebas automatizadas ejecutable de forma independiente.

### 10. Metodología

El trabajo sigue una metodología **iterativa e incremental**, con las siguientes prácticas:

**Desarrollo containerizado.** Todo el entorno se gestiona con contenedores, garantizando reproducibilidad y aislamiento de dependencias. Las dependencias se declaran y se congelan explícitamente, y los módulos upstream de la Fase 1 se fijan a versiones verificadas, para evitar rupturas por cambios no controlados.

**Control de versiones.** Git con ramas por funcionalidad y mensajes de commit siguiendo la convención *Conventional Commits*.

**Especificación previa al código.** Cada cambio estructural atraviesa un ciclo documentado de *propuesta → especificación → diseño → tareas → implementación → verificación*. Los artefactos se versionan junto con el código, de modo que toda decisión de arquitectura queda trazable a la especificación que la motivó y verificable contra la implementación que la materializó.

**Desarrollo asistido por agentes de inteligencia artificial.** La implementación se realiza con asistencia de agentes de IA que operan bajo un conjunto explícito de reglas del proyecto —convenciones de lenguaje, estructura, configuración y patrones de prueba— declaradas en el repositorio. Esta práctica es la que hace viable el alcance propuesto dentro de la carga horaria del Artículo 11: acelera las tareas mecánicas y repetitivas del desarrollo, concentrando el esfuerzo del estudiante en las decisiones de diseño, la comprensión del estándar y la validación de los resultados. No se apoya en una afirmación general sobre productividad: los artefactos de especificación, las reglas del proyecto y el registro de convenciones quedan en el repositorio como evidencia auditable, y forman parte del material entregable.

**Desarrollo guiado por pruebas.** Cada servicio incorpora una batería de pruebas automatizadas ejecutable de forma independiente, con dobles de prueba para las dependencias externas, de modo que la suite completa corra sin infraestructura. Las pruebas se escriben junto con el código que verifican.

**Contribución upstream y pruebas sin costo.** Los parches que resuelven defectos generales de los módulos de Blockcerts se proponen como Pull Requests a la organización `blockchain-certificates`. Todo el anclaje se ejerce contra redes sin costo real: Ethereum Sepolia en la Fase 1 y la Blockchain Federal Argentina en la Fase 2.

**Documentación continua.** Cada etapa produce documentación técnica que alimenta directamente el informe final.

#### 10.1. Licencias

Conforme al **Artículo 23** del reglamento, tanto el software como la documentación se publicarán bajo licencias libres:

| Componente | Licencia |
|:---------------------|:---------------------|
| Código fuente | **MIT** |
| Documentación | **CC BY-SA 4.0** |

Se elige MIT porque es la licencia de los repositorios del ecosistema Blockcerts upstream, lo que permite contribuirles los parches de la Fase 1 sin fricción legal. La documentación se publica bajo CC BY-SA 4.0 para permitir su adaptación por otras instituciones manteniendo el carácter libre de las obras derivadas.

**No se solicita excepción alguna al Artículo 23.**

### 11. Cronograma

**Duración total:** 36 semanas (9 meses) — **180 horas**, a razón de aproximadamente 5 horas semanales. Se encuadra en el Artículo 11 del reglamento, que fija un rango de 100 a 180 horas y un período de 6 a 12 meses.

#### Fase 1 — Ecosistema Blockcerts original (semanas 1 a 12, 60 horas)

| Sem. | Actividad | h |
|:-----|:-------------------------------------------------------------------|-----:|
| 1-3 | Análisis de los módulos upstream y diseño de la arquitectura containerizada | 15 |
| 4-5 | Generación de certificados: plantilla UNQ, contexto semántico, lotes desde CSV | 10 |
| 6-9 | Emisión y anclaje en Sepolia: parches de compatibilidad, PR upstream | 20 |
| 10-12 | Verificador web y resolvedor DID: empaquetado, sincronización, prueba integral | 15 |

**Entregables de la fase:** stack Blockcerts orquestado y reproducible en contenedores; flujo completo CSV → certificado firmado → verificación on-chain, validado de extremo a extremo sobre Ethereum Sepolia; Pull Request de compatibilidad enviado al proyecto upstream; informe de alcances y limitaciones del ecosistema original.

#### Fase 2 — Implementación propia UNQ-Cert (semanas 13 a 36, 120 horas)

| Sem. | Actividad | h |
|:-----|:-------------------------------------------------------------------|-----:|
| 13-15 | `unq-cert-tools`: plantillas, validación de esquema, encolado asíncrono | 15 |
| 16-19 | `unq-cert-issuer`: pipeline de emisión, árbol de Merkle, pruebas CBOR, persistencia | 20 |
| 20-22 | `unq-cert-verifier`: motor de pasos con dependencias, interfaz de verificación | 18 |
| 23-25 | `unq-cert-microsite` y extracción de `unq-cert-auth`: portal, proxy inverso, JWT | 15 |
| 26-27 | Asistente de configuración: generación de configuración, documento DID y perfil | 10 |
| 28-29 | Revocación `StatusList2021`: asignación de índices, publicación firmada, verificación | 10 |
| 30-31 | `unq-cert-email`: cuentas SMTP cifradas, envío asíncrono con reintentos | 10 |
| 32 | Evolución del asistente de configuración con los parámetros incorporados | 6 |
| 33-34 | Anclaje en BFA: validación integral y trazabilidad de transacciones | 8 |
| 35-36 | Endurecimiento para despliegue productivo e informe final | 8 |

**Entregables de la fase:** sistema UNQ-Cert completo, containerizado y reproducible, con emisión, verificación, revocación, autenticación y envío por correo; validación del anclaje sobre BFA; guía de despliegue productivo; informe final del Seminario.

> El orden de las etapas de la Fase 2 refleja la secuencia real prevista de construcción: cada servicio se apoya en los anteriores, el asistente de configuración surge cuando la configuración manual se vuelve una fuente de errores, y su evolución posterior responde a las funcionalidades que ampliaron el conjunto de parámetros.

### 12. Referencias bibliográficas

**Especificaciones y estándares**

- W3C. *Verifiable Credentials Data Model*. https://www.w3.org/TR/vc-data-model/
- W3C. *Decentralized Identifiers (DIDs) Core*. https://www.w3.org/TR/did-core/
- W3C. *Verifiable Credential Data Integrity*. https://www.w3.org/TR/vc-data-integrity/
- W3C. *RDF Dataset Canonicalization (URDNA2015)*. https://www.w3.org/TR/rdf-canon/
- W3C. *Verifiable Credentials Status List*. https://www.w3.org/TR/vc-status-list/
- W3C. *Controller Documents — Multibase*. https://www.w3.org/TR/controller-document/#multibase
- W3C CCG. *Merkle Proof Signature Suite 2019*. https://w3c-ccg.github.io/lds-merkle-proof-2019/
- Decentralized Identity Foundation. *Universal Resolver*. https://github.com/decentralized-identity/universal-resolver
- IETF. RFC 8949 — *Concise Binary Object Representation (CBOR)*.
- IETF. RFC 7517 — *JSON Web Key (JWK)*.
- Ethereum. EIP-191 — *Signed Data Standard*.

**Implementaciones de referencia**

- Blockchain Certificates. *cert-tools*, *cert-issuer*, *cert-verifier-js*, *blockcerts-verifier*. https://github.com/blockchain-certificates
- Tierion. *pymerkletools* — implementación de referencia de árboles de Merkle.

**Infraestructura nacional**

- Blockchain Federal Argentina. Documentación institucional y técnica de la red. https://bfa.ar
- Blockchain Federal Argentina. Caso de uso *Títulos Académicos*.

**Normativa**

- Universidad Nacional de Quilmes. RCDCyT 228/17 — *Reglamento del Seminario Final de la Carrera Licenciatura en Informática*.
- Universidad Nacional de Quilmes. Resolución CS N.º 458/15 y modificatorias.

