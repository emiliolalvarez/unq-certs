# Interoperabilidad con el ecosistema Blockcerts

Este capítulo contrasta la primera hipótesis del trabajo:

> Es posible desarrollar una implementación propia y homogénea del estándar Blockcerts v3 que no reutilice el código de los módulos aguas arriba y que, sin embargo, produzca credenciales verificables por herramientas Blockcerts de terceros.

La hipótesis se confirma. Pero el resultado que importa no es la confirmación, sino lo que hizo falta para llegar a ella: la implementación **no era interoperable al comenzar el experimento**, y los cinco obstáculos que lo impedían exigieron cinco métodos de detección distintos. Tres de ellos eran invisibles para cualquier prueba que el proyecto pudiera hacerse a sí mismo. Uno era una vulnerabilidad.

## Diseño del experimento

La hipótesis enuncia una sola dirección —que las credenciales propias sean verificables por terceros— pero la interoperabilidad es una relación entre dos implementaciones, y ninguna de las dos direcciones implica la otra. Un sistema puede producir documentos que otros validan y a la vez rechazar los documentos que otros producen. Por eso el experimento se diseñó en dos direcciones independientes:

- **Dirección A.** Un certificado emitido por el `cert-issuer` original, verificado por `unq-cert-verifier`.
- **Dirección B.** Un certificado emitido por `unq-cert-issuer`, verificado por `cert-verifier-js` y por la interfaz web `blockcerts-verifier`.

La dirección B es la que la hipótesis enuncia textualmente y la que tiene consecuencia institucional: una persona egresada presenta su título ante un empleador que usa el verificador estándar, no el nuestro. La dirección A es la que hace falta para que la afirmación signifique algo más que una coincidencia de formato.

Se midieron en ese orden porque la primera solo requería material ya existente, mientras que la segunda exigió poner en funcionamiento el verificador de referencia.

El criterio de éxito se fijó de antemano: **todos los pasos de verificación que no dependan de la configuración del entorno deben aprobar**, en ambas direcciones.

## Material y método

El ecosistema original se conserva en un repositorio propio, con los cuatro servicios fijados a commits específicos. Ese repositorio conserva además **seis certificados firmados por el `cert-issuer` original** y anclados en Ethereum Sepolia, que son el material de la dirección A.

Para la dirección B se puso en funcionamiento `blockcerts-verifier` del mismo repositorio, en el commit `4443fa2`, que incorpora `cert-verifier-js` en su versión 6.38.1. La verificación se ejecutó de dos formas independientes:

- **Por biblioteca**, invocando `cert-verifier-js` desde Node. Requiere sustituir `globalThis.self` y `globalThis.crypto`, porque el paquete publica el empaquetado destinado al navegador.
- **Por interfaz web**, con el certificado comprimido y codificado en la cadena de consulta.

La duplicación no fue redundante: como se verá, uno de los cinco defectos **solo se manifiesta en un navegador** y la ejecución desde Node lo pasa por alto.

Una diferencia estructural entre ambas familias de certificados condiciona todo lo que sigue y conviene declararla de entrada. El contexto, el tipo y la suite criptográfica coinciden; el campo `credentialStatus` está presente en los certificados propios y ausente en los del ecosistema original. Esa ausencia confirma empíricamente algo que el análisis previo afirmaba: **el ecosistema original no implementa el mecanismo de revocación**, aunque el estándar lo especifique.

## Dirección A: un certificado legítimo rechazado

La primera verificación de un certificado del `cert-issuer` original contra el sistema propio, tal como estaba desplegado, produjo un veredicto negativo:

```
VEREDICTO: INVÁLIDO

  s01      OK  Parse certificate
  s02      OK  Resolve DID
  s03   FALLA  Check revocation — No revocation status defined
  s04..s15  omitidos (10 pasos) — Skipped: depends on Check revocation
```

Es una falsación directa de la hipótesis en esta dirección, y de la peor clase: el verificador no solo rechaza un certificado legítimo, sino que al omitir diez pasos **el informe no permite siquiera determinar si el documento es criptográficamente íntegro**.

La causa fueron dos defectos propios que se componen. El primero trataba la ausencia de `credentialStatus` como un fallo, cuando ese campo es opcional en el modelo de datos de W3C [@w3c-vc-data-model]: una credencial que no lo declara simplemente no es revocable, que es un estado válido y no un error. El segundo hacía de la revocación una compuerta: diez de los quince pasos la declaraban entre sus dependencias.

La intención de la compuerta —si está revocado, no seguir— confunde dos cosas distintas. Una credencial revocada **sigue siendo criptográficamente válida**; lo que dejó de estar es vigente. Tratar la vigencia como condición para examinar la integridad convierte cualquier error en ese paso en una pérdida total de diagnóstico.

Por separado, cada defecto sería menor. Juntos hacían que el verificador rechazara toda credencial Blockcerts que no usara StatusList2021, categoría que incluye la totalidad de la salida de la implementación de referencia.

### Aislamiento

Para distinguir entre una política de validación equivocada y una incompatibilidad de fondo, se reejecutó la verificación del mismo certificado retirando únicamente la compuerta de revocación, sin tocar ningún otro paso.

El resultado fue de catorce pasos aprobados sobre quince. El único fallo restante consignaba una diferencia de identificador de cadena: el certificado estaba anclado en Sepolia y el verificador apuntaba a BFA. Apuntado a Sepolia, el fallo se desplazó a la comparación de la dirección del emisor, por una colisión entre dos entornos de prueba que comparten el mismo identificador `did:web` con claves distintas.

Ninguno de los dos fallos era de protocolo. Ambos eran del entorno.

### Prueba fiel

Que los fallos fueran atribuibles al entorno es una afirmación que hay que sostener, no declarar. Reconstruí las dos condiciones para obtener una verificación sin salvedades: la red de anclaje se apuntó a Sepolia, que es donde están anclados esos certificados, y el microsite pasó a servir el documento DID que les corresponde.

La segunda decisión merece justificación, porque podría parecer una concesión. Ambos proyectos usan `did:web:localhost:8007`; servir el documento DID que corresponde al certificado bajo prueba **reconstruye lo que ocurriría si ese emisor estuviera publicado en su propio dominio**, que es la situación real. La colisión es un artefacto de que dos entornos de prueba compartan una dirección local, no una propiedad del sistema.

El resultado fue **válido, catorce pasos aprobados sobre quince**. El único paso no aprobado es el de revocación, que queda omitido porque el certificado no declara `credentialStatus` —el comportamiento correcto—. Repetido sobre los seis certificados disponibles, el resultado fue idéntico en los seis: no depende de un caso particular.

Lo que aprueba en esa corrida es el núcleo de la interoperabilidad criptográfica, y conviene enumerarlo porque cada paso prueba una cosa distinta.

| Garantía | Paso que la establece | Qué prueba |
|:-------------------|:-------------------------------|:-----------------------------------------------|
| Integridad documental | `Compare hashes` | La canonicalización URDNA2015 y el hash propios reproducen exactamente el valor que calculó el `cert-issuer` original |
| Inclusión en el lote | `Verify Merkle proof` | El árbol propio valida una prueba de inclusión generada por código ajeno |
| Inmutabilidad | `Fetch transaction`, `Verify on-chain anchor` | El anclaje se resuelve y se corresponde con la raíz |
| Identidad del emisor | `Extract public key`, `Derive Ethereum address`, `Compare issuer address` | La clave del documento DID deriva en la dirección que firmó la transacción |
| Vigencia | `Verify validity start date`, `Check expiration` | Las fechas se interpretan igual en ambas implementaciones |

: Garantías establecidas por la verificación de un certificado ajeno en la dirección A.

```{=typst}
<tbl-garantias-a>
```

La primera fila es la más exigente. La canonicalización de un grafo RDF [@w3c-rdf-canon] es un procedimiento en el que cualquier divergencia de un solo carácter produce un hash distinto, y las dos implementaciones no comparten una línea de código: el emisor original canoniza en JavaScript y el verificador propio en Python. Que el hash coincida es la evidencia más fuerte de compatibilidad que el experimento podía producir.

**La hipótesis queda confirmada en esta dirección**, y la distinción que el capítulo debe sostener es la siguiente: la implementación era interoperable a nivel de protocolo desde el principio; el verificador, tal como estaba configurado, no lo era. La diferencia es de política de validación, no de compatibilidad criptográfica.

## Dirección B: cinco defectos entre la especificación y la práctica

La dirección B falló de entrada, y siguió fallando cuatro veces más. Cada corrección destapaba el defecto siguiente.

Los cinco aparecen a continuación en el orden en que se revelaron, que es también el orden en que aumenta el realismo del método que hizo falta para encontrarlos. Esa correspondencia no es casual y es el hallazgo metodológico del capítulo.

| Defecto | Qué fallaba | Método que lo reveló |
|:-----------------------------|:-------------------------------------------|:-------------------------|
| **Suite de firma no reconocida** | La lista de revocación se firmaba con una suite que el verificador de referencia no admite | Leer el código ajeno |
| **Lista más corta que el mínimo** | La capacidad de la lista estaba por debajo del piso que exige la especificación | Leer el código ajeno |
| **Revocación fuera del hash** | Los términos de `credentialStatus` no entraban en el hash anclado | Ejecutar la biblioteca ajena |
| **Emisor sin clave pública** | El perfil del emisor no declaraba `publicKey` | Ejecutar la biblioteca ajena |
| **Lista sin CORS** | La lista de revocación no autorizaba la lectura desde otro origen | Ejecutar en un navegador, desde otro origen |

: Los cinco defectos de interoperabilidad y el método que reveló a cada uno.

```{=typst}
<tbl-cinco-defectos>
```

### Los dos que se anticiparon leyendo

**Suite de firma no reconocida.** La lista de revocación se firmaba con `ethereum-personal-sign-2023`, que no figura entre las suites que `cert-verifier-js` reconoce. Como la sola presencia de `credentialStatus` dispara la verificación completa de la lista, **todo certificado propio era rechazado**, con independencia de su propia corrección.

La migración a `EcdsaSecp256k1Signature2019` usa la misma curva y la misma clave. Vale la pena señalar por qué el defecto existió: la decisión original se había justificado frente a `merkle-proof-2019` —correctamente, porque la lista no se ancla— pero sin evaluar la suite estándar de firma directa, que cumplía el mismo requisito y además era interoperable. El error no estuvo en la comparación sino en el conjunto de alternativas que se comparó.

**Lista más corta que el mínimo.** El verificador de referencia exige una longitud mínima de 131.072 posiciones y rechaza las listas más cortas sin leerlas. La capacidad propia era de 100.000. El mínimo responde a la exigencia de privacidad de rebaño de la especificación [@w3c-status-list]: una lista corta identifica a quien la consulta.

Ambos defectos se anticiparon leyendo el código del verificador ajeno antes de ejecutar nada. Los tres siguientes no eran legibles.

### Los dos que aparecieron al ejecutar

**Revocación fuera del hash.** La primera ejecución real falló en el tercer paso, al calcular el hash local, con un mensaje sobre campos no mapeados durante la normalización JSON-LD: `StatusList2021Entry`, `statusListCredential`, `statusListIndex`, `statusPurpose`.

El contexto del certificado no declaraba el vocabulario de la lista de estado. JSON-LD descarta los términos que no puede mapear durante la canonicalización, y las dos implementaciones difieren en cómo lo hacen: **la implementación en JavaScript aborta; la implementación en Python los descarta en silencio.** Esa asimetría es lo que mantuvo oculto el defecto, y lo que lo convierte en una vulnerabilidad. La sección siguiente lo trata aparte.

**Emisor sin clave pública.** Corregido el contexto y reemitido el certificado, la verificación avanzó hasta el noveno paso y falló al interpretar las claves del emisor. La rutina correspondiente lee un campo `publicKey` del perfil del emisor y falla al recorrer un arreglo indefinido.

El perfil propio no declaraba ese campo porque `unq-cert-verifier` obtiene la clave resolviendo el documento DID y nunca lo consulta. Es un caso instructivo: el campo es redundante **para quien implementó ambos extremos**, y por eso se omitió. Para un tercero no lo es.

### El que solo aparece en un navegador

**Lista sin CORS.** Con los cuatro anteriores corregidos, la verificación por biblioteca dio resultado positivo. La interfaz web, en cambio, informó que no había podido encontrar la lista de estado en la dirección indicada.

El mensaje es engañoso: el punto de acceso respondía correctamente. Lo que faltaba era la cabecera que autoriza la lectura desde otro origen. Un verificador de terceros se ejecuta **en el navegador de quien verifica**, en un origen distinto del nuestro, y el navegador bloqueaba la respuesta. El documento DID y el perfil del emisor ya enviaban esa cabecera; el punto de acceso de la lista de revocación, no.

Es invisible para una consulta por línea de comandos, para la biblioteca ejecutada desde Node y para toda la suite de pruebas del proyecto: los tres ignoran esa política, que es una restricción del navegador y no del protocolo.

## Una vulnerabilidad: la revocación fuera del hash anclado

De los cinco, este merece tratamiento aparte, porque no es un problema de compatibilidad con consecuencias de compatibilidad: es un problema de compatibilidad con consecuencias de seguridad.

Al descartarse en silencio durante la canonicalización, los términos de `credentialStatus` **nunca entraron en el hash anclado**. El campo viajaba dentro del documento, pero fuera de lo que la prueba de Merkle protege. Sobre el mismo certificado, modificando únicamente la posición en la lista y la dirección de la lista misma:

```
índice 3562, lista propia            → 9f8a05cba63270a2…3f59eeab
índice 99999, lista de un atacante   → 9f8a05cba63270a2…3f59eeab
```

Los dos hashes son idénticos. La consecuencia es directa: una credencial **revocada** puede reapuntarse a una lista de estado bajo control de quien la presenta, conservando una prueba de Merkle válida y un anclaje que se resuelve correctamente. El verificador propio la daría por vigente.

Ninguna prueba interna podía encontrarlo. El emisor y el verificador descartaban los mismos términos, los hashes coincidían y no había ninguna anomalía observable. El defecto solo se hace visible desde una implementación que trata el mismo caso de otra manera —y lo trata de otra manera, precisamente, porque nadie se puso de acuerdo en qué hacer con un término no mapeado.

Esta es la razón por la que el capítulo sostiene que la interoperabilidad no se verifica leyendo especificaciones.

### Solo se corrige reemitiendo

Aquí el resultado deja de ser técnico. Los otros cuatro defectos son del despliegue: se corrigen una vez y la corrección alcanza a todos los certificados, incluidos los ya emitidos. Este **viaja dentro de cada certificado**, en el contexto que quedó comprendido en el hash anclado. Es una diferencia de naturaleza, no de grado.

**Todo certificado emitido antes de la corrección debe reemitirse.** No hay reparación posible: el hash está anclado y cualquier modificación del documento lo invalida, de modo que el vínculo con su casilla de revocación no puede adquirir protección criptográfica sin emitir el documento de nuevo. Cuántos sean es indiferente —cinco o cinco mil—: el efecto sobre cada uno es el mismo y la consecuencia no admite grados.

En este caso la reemisión no tuvo costo institucional, porque el sistema todavía no había emitido ninguna credencial real: los certificados afectados provenían del desarrollo y de la campaña de medición del capítulo siguiente. Pero eso es una circunstancia afortunada y no una atenuante. El defecto estuvo presente durante todo el desarrollo y habría alcanzado a cada credencial emitida si el sistema hubiera entrado en producción antes de este experimento.

De ahí la regla que el resultado deja para la operación: hay cambios cuyo efecto no alcanza a lo ya emitido y que solo se subsanan reemitiendo. Conocer cuáles son **antes** de emitir en producción, y no después, es lo que convierte un defecto encontrado a tiempo en una garantía de proceso. Esa clasificación se produjo como consecuencia del experimento.

Un contraste ilustra por qué el problema era indetectable desde adentro. Verificados los dos certificados —uno anterior y otro posterior a las correcciones— contra el mismo entorno ya corregido:

| Certificado | Declara el vocabulario de la lista | `cert-verifier-js` | `unq-cert-verifier` |
|:---------------------------|:-----------------------|:-----------------------|:-----------------------|
| Anterior a las correcciones | no | fallo, campos no mapeados | válido, 15 de 15 |
| Posterior a las correcciones | sí | correcto | válido, 15 de 15 |

: Contraste entre un certificado anterior y otro posterior a las correcciones, verificados ambos contra el mismo entorno corregido.

```{=typst}
<tbl-contraste>
```

Que el certificado anterior siga aprobando los quince pasos del verificador propio es exactamente el síntoma: **nunca fue interoperable, y desde adentro no se nota.**

## Correcciones y verificación posterior

Las cinco correcciones se distribuyeron entre cuatro componentes: la suite de firma y la capacidad de la lista en el emisor, el vocabulario declarado en la plantilla del certificado, el campo redundante en el perfil del emisor y la cabecera en la configuración del servidor del microsite. Cada una tiene una prueba que falla contra el estado anterior; la que fija la vulnerabilidad comprueba que los términos de `credentialStatus` quedan comprendidos en el hash.

Con las cinco aplicadas, un certificado emitido de nuevo y anclado en Sepolia aprobó **los dieciséis pasos** de `cert-verifier-js`, y el resultado se confirmó en la interfaz web. El paso que más importa es el de comprobación del estado de revocación: la implementación de referencia **validó la firma de nuestra lista de revocación**, lo que cierra el círculo abierto por el primer defecto.

Queda una corrección identificada y no aplicada. La compuerta de revocación sobre los otros diez pasos sigue vigente: ya no afecta a los certificados que no declaran `credentialStatus`, pero mantiene el problema original para uno efectivamente revocado, cuyo informe pierde todo diagnóstico sobre su integridad. Es una decisión de diseño a revisar por separado y se consigna como deuda conocida, no como resultado.

## El costo de interoperabilidad de anclar en BFA

La verificación de la dirección B se hizo sobre un certificado anclado en Sepolia. La elección no fue casual: **un certificado anclado en BFA no es verificable hoy por una herramienta Blockcerts estándar.** Conviene precisar por qué, porque el resultado toca la relación entre esta hipótesis y la siguiente.

El certificado no es el problema. Todo lo que define la interoperabilidad a nivel de protocolo ya quedó demostrado, y un certificado anclado en BFA es idéntico a uno anclado en Sepolia salvo en un campo: el identificador de cadena. Lo que falta no está en el documento sino en la **infraestructura de consulta**: el verificador necesita leer la transacción de anclaje y no tiene forma de llegar a la red.

| # | Barrera | ¿Se salva configurando? |
|:-----|:-------------------------------------------------------------|:-------------------------------|
| 1 | La lista de redes admitidas es un enumerado cerrado y BFA no figura en él | No. Requiere modificar la biblioteca |
| 2 | Ningún explorador público conoce BFA | En parte. La biblioteca admite declarar a mano un nodo con interfaz de consulta remota |
| 3 | El nodo de BFA exige una cabecera de autenticación y devuelve 401 sin ella; el consultor genérico de la biblioteca no envía cabeceras personalizadas | No. Requiere modificar la biblioteca |

: Barreras verificadas para consultar un anclaje en BFA desde una herramienta Blockcerts estándar.

```{=typst}
<tbl-barreras-bfa>
```

Un matiz que conviene no omitir, porque afecta también a Sepolia: aun sobre esa red, la verificación depende de que quien verifica tenga configurada una clave de acceso a un explorador. Sin ella, la consulta se rechaza, la biblioteca recurre a una alternativa que no cubre Sepolia, y la verificación —que llega intacta hasta el anclaje— se corta ahí. Es decir que **la verificabilidad no es una propiedad solo del certificado, sino también del despliegue de quien verifica.** Fuera de la red principal de Ethereum, un verificador sin configurar no alcanza.

Ninguna de las tres barreras es una limitación del estándar ni del diseño del sistema: son ausencias en una biblioteca de código abierto, subsanables mediante contribuciones a los repositorios del ecosistema [@blockcerts] —el mismo mecanismo que ya se utilizó para los parches de compatibilidad tratados en el capítulo 8—. La segunda de ellas, permitir cabeceras personalizadas en el consultor genérico, es la de mayor valor y **no es específica de BFA**: hoy la biblioteca no puede consultar ningún nodo que requiera autenticación, lo cual es habitual en despliegues institucionales.

Que las contribuciones sean técnicamente viables no garantiza que sean aceptadas: eso depende del criterio y de los tiempos de quienes mantienen esos repositorios, y mientras no lo sean la limitación subsiste y corresponde declararla. Pero la vía está probada y no es una conjetura: una contribución de este mismo trabajo al mismo conjunto de repositorios —las correcciones de compatibilidad que documenta el capítulo 8— fue revisada e incorporada en ocho días [@pr-cert-issuer-354].

## Amenazas a la validez

| Amenaza | Tratamiento |
|:-------------------------------------|:-------------------------------------------------------------|
| Se verificó contra una instancia propia del verificador de referencia y no contra un servicio operado por terceros | Los servicios públicos del ecosistema no respondían durante la campaña. La biblioteca es la oficial y el código está fijado a un commit, de modo que el resultado es técnicamente equivalente; aun así, no corresponde presentarlo como validación por un tercero independiente |
| El verificador de referencia usó el resolvedor DID propio | La dirección del resolvedor es un parámetro de configuración previsto por la biblioteca, y el objeto bajo prueba es el verificador, no el resolvedor |
| La dirección A se midió al principio sobre un solo certificado | Se repitió sobre los seis disponibles, con resultado idéntico |
| La dirección A exigió reconstruir la red de anclaje y el documento DID del entorno | Ambas condiciones quedaron declaradas, con respaldo y restauración de la configuración. Reconstruyen la situación de un emisor publicado en su propio dominio, que es la real |
| La versión fijada del ecosistema podría diferir de la vigente | Verificado: la especificación de versión resuelve a la última publicada de la misma rama mayor |
| Ejecutar la biblioteca desde Node exigió sustituir globales del navegador | Afecta al arranque del módulo, no a la lógica de verificación. El mismo resultado se confirmó en la interfaz web, sin sustitución |
| Los defectos los encontró y los corrigió quien escribió el sistema | Los cinco están documentados junto con el método que reveló a cada uno, incluida la vulnerabilidad. Las correcciones tienen pruebas que fallan contra el estado anterior |

: Amenazas a la validez del experimento de interoperabilidad y su tratamiento.

```{=typst}
<tbl-amenazas-e1>
```

## Discusión

La hipótesis se confirma en las dos direcciones: los seis certificados del ecosistema original resultaron válidos ante el verificador propio, y un certificado propio resultó válido ante la implementación de referencia, tanto por biblioteca como en un navegador.

Pero el experimento deja un resultado que no estaba previsto al diseñarlo y que vale más que la confirmación.

**La interoperabilidad no se verifica leyendo especificaciones: se verifica ejecutando contra una implementación ajena.** Los cinco defectos exigieron métodos de detección crecientes en realismo, y tres de ellos —incluida la vulnerabilidad— eran estructuralmente indetectables para cualquier prueba interna, porque en cada caso el emisor y el verificador propios compartían el mismo malentendido. La revocación fuera del hash lo muestra en su forma más nítida: dos implementaciones que descartan los mismos términos producen hashes que coinciden, y nada delata que ambas estén equivocadas.

Esto no es una crítica a la suite de pruebas del proyecto. Es una limitación estructural de la autovalidación, y se sostiene con independencia de cuántas pruebas se escriban: **un sistema que solo se prueba contra sí mismo puede ser internamente consistente y externamente incompatible sin que nada lo delate.** La única prueba que falsa esa condición es la ejecución contra código que no se escribió.

Hay una consecuencia de diseño que excede a este trabajo. El defecto del emisor sin clave pública —un campo redundante— existió porque quien implementa los dos extremos elimina naturalmente lo que le resulta redundante. La redundancia que sobra dentro de un sistema es, muchas veces, lo que permite que otro lo lea.

Por último, el capítulo deja planteada una disyuntiva que el siguiente vuelve más aguda. La interoperabilidad quedó demostrada sobre Sepolia; anclar en BFA hoy implica renunciar a la verificación por herramientas estándar, hasta que exista soporte aguas arriba o quien verifica se configure explícitamente contra un nodo autenticado. La Universidad elige, por ahora, entre una red que le conviene operativamente y una que sus contrapartes pueden verificar sin configuración previa. La vía para eliminar la disyuntiva está identificada y es acotada, pero no depende del proyecto.
