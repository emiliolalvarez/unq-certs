# Documentación de diseño de software

> Anexo obligatorio por el Artículo 37 del reglamento, que lo exige cuando el trabajo incluye código fuente, y por el ítem 7 del Anexo III.

El criterio de reparto entre el cuerpo y este anexo está declarado en el capítulo 10: la arquitectura conceptual va al cuerpo porque es parte del argumento, y la referencia detallada va acá porque interrumpiría la lectura sin agregar al razonamiento. Lo que sigue es esa referencia.

## El esquema de la base de datos

El sistema persiste tres clases de estado, cada una a cargo de un servicio distinto. Ninguna de ellas es el certificado como fuente de verdad: el documento firmado es autocontenido, y se conserva para poder servirlo.

### Certificados emitidos

| Columna | Tipo | Contenido |
|:--------------|:--------------|:--------------------------------------------|
| `id` | `INT` | Clave primaria |
| `body` | `JSON` | El certificado firmado completo |
| `merkle_root` | `VARCHAR(66)` | Raíz del lote al que pertenece |
| `tx_hash` | `VARCHAR(66)` | Transacción donde se ancló esa raíz |
| `chain_type` | `VARCHAR(50)` | Familia de red |
| `chain_id` | `INT` | Identificador de cadena |
| `filename` | `VARCHAR(255)` | Nombre del archivo servido |
| `created_at` | `DATETIME` | Fecha de emisión |

: Tabla `issued_certificates`.

```{=typst}
<tbl-a-emitidos>
```

La columna de identificador de cadena se agregó después de la creación original de la tabla. Su ausencia inicial es lo que motivó uno de los tres ciclos de especificación que el capítulo 18 analiza: sin ella, un certificado no podía distinguir en qué red estaba anclado.

### Estado de revocación

Tres tablas sostienen lo que el capítulo 13 describe. La primera es un catálogo de estados posibles; la segunda declara las listas; la tercera asigna una posición a cada credencial.

| Columna | Tipo | Contenido |
|:--------------|:--------------|:--------------------------------------------|
| `id` | `BIGINT` | Clave primaria |
| `purpose` | `VARCHAR(32)` | Propósito de la lista |
| `list_number` | `INT` | Número con el que la lista se publica |
| `capacity` | `INT` | Posiciones que admite |
| `next_index` | `INT` | Próxima posición a asignar |
| `version` | `BIGINT` | Se incrementa con cada revocación |
| `created_at`, `updated_at` | `DATETIME` | — |

: Tabla `status_lists`. La pareja propósito y número es única.

```{=typst}
<tbl-a-listas>
```

| Columna | Tipo | Contenido |
|:-----------------|:--------------|:-------------------------------------|
| `id` | `BIGINT` | Clave primaria |
| `certificate_id` | `INT` | Certificado, admite nulo |
| `status_list_id` | `BIGINT` | Lista a la que pertenece |
| `status_index` | `INT` | Posición dentro de esa lista |
| `status_id` | `TINYINT` | Estado, contra el catálogo |
| `revoked_at` | `DATETIME` | Cuándo se revocó, si se revocó |
| `revoked_reason` | `VARCHAR(255)`| Motivo |
| `created_at`, `updated_at` | `DATETIME` | — |

: Tabla `certificate_status_entries`.

```{=typst}
<tbl-a-entradas>
```

Dos restricciones de unicidad expresan invariantes del capítulo 13 y conviene señalarlas, porque son la garantía de que el mecanismo no se rompa por concurrencia: **un certificado tiene a lo sumo una entrada**, y **una posición dentro de una lista pertenece a lo sumo a una entrada**. La segunda es la que impide que dos emisiones simultáneas reciban la misma casilla.

Que el certificado admita nulo es el resultado de la tercera migración, y responde a que la posición se reserva **antes** de que el certificado exista: el orden del pipeline lo exige, porque el bloque de estado tiene que estar en el documento antes de canonizarlo.

### Usuarios y cuentas de envío

Los servicios de autenticación y de correo crean y administran sus propias tablas. La de usuarios guarda credenciales con su resumen criptográfico y la condición de administrador; la de cuentas de envío guarda la configuración de cada servidor de correo con su contraseña cifrada.

## La interfaz de programación

Las rutas se agrupan por servicio. La columna de acceso distingue tres situaciones: **público** es accesible sin autenticación desde fuera del sistema; **interno** solo es alcanzable desde la red de contenedores; **administrador** exige sesión con esa condición.

Vale recordar dónde se aplica ese control: en el borde, como explica el capítulo 10, no en cada servicio.

| Servicio | Rutas | Notas |
|:--------------------|:------|:------------------------------------------------|
| `unq-did-resolver` | 2 | Comprobación de estado y resolución de identificadores, en el formato del resolvedor universal |
| `unq-cert-tools` | 5 | Plantillas y generación de credenciales sin firmar, en forma directa o encolada |
| `unq-cert-issuer` | 11 | Firma y anclaje, revocación, consulta de lo emitido, y la publicación pública de la lista de estado |
| `unq-cert-verifier` | 5 | Verificación por documento o por documento comprimido, interfaz web y consulta por identificador |
| `unq-cert-auth` | 8 | Sesión y administración de usuarios |
| `unq-cert-email` | 8 | Cuentas de envío y encolado de notificaciones |

: Rutas por servicio. El detalle completo está en el código y en la documentación interactiva que cada servicio publica.

```{=typst}
<tbl-a-rutas>
```

Dos rutas merecen mención porque son las únicas que un tercero ajeno a la institución consume: **la publicación de la lista de estado** y **la consulta de un certificado por su identificador**. Ambas son públicas por necesidad, y los capítulos 13 y 16 explican qué exige esa condición más allá de no pedir contraseña.

El microsite no expone rutas propias: enruta las anteriores y sirve los dos documentos de identidad del emisor como archivos estáticos.

## Las migraciones

El esquema evoluciona con migraciones progresivas registradas en una tabla de control. Cada una tiene un nombre ordenado y se aplica al iniciar el servicio solo si no figura como aplicada.

| Migración | Qué hace |
|:-------------------------------------------|:-------------------------------------------|
| `0001_issued_certificates` | Crea la tabla de certificados emitidos |
| `0002_revocation_status` | Crea las tres tablas de revocación |
| `0003_revocation_certificate_id_nullable` | Permite reservar una posición antes de que el certificado exista |

: Migraciones del esquema, en orden de aplicación.

```{=typst}
<tbl-a-migraciones>
```

La regla que gobierna este mecanismo es que **las migraciones son acumulativas e inmutables**: no se eliminan ni se modifican las ya aplicadas, y un cambio posterior se expresa agregando una nueva. Es la misma lógica que rige los certificados emitidos, y por la misma razón: lo que ya ocurrió en una instalación en producción no se puede reescribir desde el código.

## El formato de la configuración

La configuración se reparte en dos archivos según un criterio único: **lo secreto va en uno, lo estructural en el otro**.

Los secretos son las contraseñas de la base y de la cola, el secreto de firma de sesiones, el testigo de acceso al nodo y la ruta a la clave privada del emisor. No se versionan.

Lo estructural se declara en un archivo que sí se versiona y que se monta en todos los servicios en modo de solo lectura.

| Sección | Qué declara |
|:---------------|:-------------------------------------------------------------|
| `public` | Esquema, dominio y puerto públicos. **Las demás direcciones públicas se derivan de acá** |
| `internal` | Direcciones internas de los servicios |
| `blockchain` | Nodo, familia de red, identificador de cadena, dirección emisora, método de verificación y cabeceras |
| `tools` | Identificador del emisor usado al generar |
| `issuer` | Capacidad de la lista de revocación, tamaño de lote y tiempo de espera del consumidor |
| `verifier` | Resolvedor, dirección del microsite, reescritura de nombres y tiempo de espera |
| `did_resolver` | Puerto, certificados, dominios admitidos y reescritura de nombres |
| `auth` | Dirección de escucha |
| `rabbitmq` | Nodo y nombres de las colas |
| `mysql` | Nodo, puerto, base y usuario |

: Secciones del archivo de configuración estructural.

```{=typst}
<tbl-a-config>
```

Dos rasgos de este formato responden a problemas concretos que el trabajo encontró.

**Las direcciones públicas se derivan y no se repiten.** El capítulo 10 explica por qué: un dato que hay que escribir en cinco lugares se escribe mal en cuatro.

**Las cabeceras del nodo se declaran acá y su valor puede venir del entorno.** Una cabecera es estructura —que el nodo exija autenticación es una propiedad del despliegue— pero su valor es secreto. El formato admite ambas cosas: la cabecera se declara con nombre fijo y el valor se resuelve desde el entorno en tiempo de ejecución. Es, como señala el capítulo 16, exactamente la capacidad que a las herramientas del ecosistema les falta.
