# Registro de escritura

> Decisiones tomadas de una vez para no volver a tomarlas en cada capítulo. Si una de estas reglas estorba en un caso concreto, se rompe y se anota acá por qué.

## Persona y voz

**Impersonal por defecto; primera persona del singular para las decisiones.**

> Se midió el gas consumido en lotes de 1 a 100 credenciales.
> **Decidí** conservar el formato del documento y reimplementar el código.

El impersonal es el registro esperado para describir procedimientos y resultados. Pero el trabajo es individual y varias decisiones de arquitectura son discutibles: esconderlas detrás de un «se decidió» las presenta como inevitables cuando no lo fueron. Donde hay una elección que el jurado podría objetar, quien eligió aparece.

Nunca la primera persona del plural. No hay plural.

## Tiempo verbal

| Se escribe en… | Para… |
|---|---|
| Pretérito | lo que se hizo, se midió o se encontró |
| Presente | lo que el sistema hace, y lo que una especificación establece |

> El verificador **recorre** el grafo de pasos. La primera campaña **arrojó** una mediana de 5,89 s.

## Claridad de la prosa

Cinco vicios detectados en la primera revisión de lectura. Conviene revisarlos antes de dar un capítulo por escrito.

**No contar hacia adelante.** «Agrega tres cosas. La primera… La segunda… Y la tercera…» obliga a retener una lista numerada y volver atrás a contarla. Si los elementos tienen nombre, se los nombra; si son largos, van en párrafos aparte con la idea en negrita al principio.

> ✗ Los tres términos importan. Que sea dato estructurado…
> ✓ Esa definición tiene tres partes y cada una resuelve algo distinto. Que sea **dato estructurado** permite…

**Sujetos concretos.** El sujeto de una oración debería ser una cosa, no una abstracción.

> ✗ La magnitud de su exigencia es lo que hace del capítulo 16 una prueba concluyente.
> ✓ Que el hash coincida es la evidencia más fuerte de compatibilidad.

**Una idea por oración.** Si hay dos puntos seguidos de dos cosas unidas por «y», probablemente sean dos oraciones.

**Los incisos con raya, con moderación.** Una raya que parte la oración principal obliga a retener el hilo. Si el inciso es largo, va antes o después, no en el medio.

**Nombrar aquello a lo que se remite.** «La que se acaba de mencionar», «lo dicho más arriba», «esa decisión» obligan a volver atrás a buscar el referente. Si la cosa tiene nombre, se la nombra, aunque se repita una palabra.

> ✗ Su dificultad real es la que se acaba de mencionar: dar un orden a algo que no lo tiene.
> ✓ La dificultad real es otorgar un orden a algo que no lo tiene.

**Sujeto explícito.** Una oración que empieza con un verbo impersonal deja al lector adivinando de qué se habla.

> ✗ Se complica cuando el grafo contiene nodos sin identificador propio.
> ✓ A eso se suma un segundo problema: el grafo puede contener nodos sin identificador propio.

**Artículo indefinido al introducir.** Al presentar un objeto por primera vez va «un», no «el»; y conviene decir qué es antes de operar sobre él.

> ✗ El procedimiento toma el grafo y produce una serialización.
> ✓ El procedimiento toma un grafo —en este caso, el que representa al documento— y produce una serialización.

**Sin anuncios.** «Conviene advertir algo sobre lo que viene», «el costo es el correlato exacto de la virtud», «la pregunta interesante no es X sino Y». La oración siguiente ya lo dice mejor: estas solo la demoran.

**No abusar de «afirmación: justificación».** La fórmula "se decidió X: razón de X" es útil una vez, cansa repetida en cada párrafo. Alternar con otras formas —la razón primero, la afirmación disuelta en la oración, dos oraciones separadas sin el dos puntos— evita que todo el texto suene a la misma plantilla.

## Referencias entre capítulos

**Evitar nombrar números de capítulo, en cualquier dirección.** No es que esté prohibido, pero no debe ser la forma habitual de referirse a otra parte del trabajo. Nombrar "el capítulo 7" o "el capítulo 18" exige que el lector recuerde qué hay ahí, y si el capítulo es posterior y todavía no se leyó siguiendo el orden natural del libro, lo deja sin ningún apoyo. Por defecto, la referencia va sin número:

> ✗ El capítulo 18 documenta que dos servicios pueden quedar congelados en versiones incompatibles entre sí.
> ✓ Más adelante en este trabajo se muestra que dos servicios pueden quedar congelados en versiones incompatibles entre sí.

**Hacia adelante, siempre general.** Una referencia a algo que el lector no leyó todavía nunca lleva número de capítulo —ni falta que hace: alcanza con afirmar el hecho ("se muestra más adelante", "un experimento posterior") sin señalar dónde.

**La Parte I no se refiere a las Partes II y III**, ni siquiera en forma general. Un lector del capítulo 2 no puede entender una mención a algo que ocurre mucho después, y la referencia lo deja con la sensación de que le falta algo. Si el marco conceptual necesita afirmar un hecho, lo afirma como hecho, sin remitir a ningún lado:

> ✗ Omitirlo resultó ser uno de los cinco defectos de interoperabilidad del capítulo 16.
> ✓ El perfil debe declarar un campo que el verificador propio jamás usa, y omitirlo no produce ningún síntoma local.

**Hacia atrás, general también por defecto.** "En capítulos anteriores" o "como se vio antes" alcanza casi siempre. El número solo se justifica cuando el lector necesita ubicar algo puntual —una tabla, una cifra— que de otro modo tendría que buscar.

## Terminología

Se fija de entrada y no se alterna. Alternar sinónimos, que en literatura es virtud, en un texto técnico hace dudar de si se está hablando de lo mismo.

| Se usa | No se usa |
|---|---|
| anclaje, anclar | *anchoring*, sellado, registro |
| credencial | certificado, salvo cuando el documento se llama así en el ecosistema Blockcerts |
| emisor, verificador, tenedor | *issuer*, *verifier*, *holder* |
| lote | *batch* |
| cola de mensajes | *queue*, broker |
| canonicalización | normalización |
| red de anclaje | blockchain, a secas |
| upstream | *aguas arriba* — se usa la palabra en inglés, que es también la que usa la propuesta |

Los nombres de identificadores, campos, tipos y archivos van en monoespaciado y **en su idioma original, sin traducir**: `credentialStatus`, `EcdsaSecp256k1Signature2019`, `unq-cert-issuer`. Traducirlos los vuelve imposibles de buscar en el código.

## Convenciones tipográficas del castellano

- Comillas angulares para las citas breves: «así».
- Raya —así— para los incisos, no guion ni paréntesis anidados.
- Coma decimal y punto de miles: 8,63 s; 131.072 bits.
- Unidades separadas del número por espacio: 23.176 gas, 5,89 s.
- Siglas sin puntos: BFA, W3C, DID. Se desarrollan la primera vez que aparecen.

## Tratamiento de la evidencia

Regla dura para la Parte III: **toda afirmación cuantitativa remite a un archivo del acervo de evidencia**. Si un número no se puede rastrear hasta una medición archivada, no entra.

Los tres capítulos de resultados comparten la misma estructura —diseño, material y método, resultados, amenazas a la validez, discusión— para que se lean como experimentos y no como relatos. Esa simetría es deliberada y no se rompe.

Las amenazas a la validez no son una formalidad. Un capítulo de resultados sin esa sección da a entender que no se pensó en qué podría estar mal.

## Figuras y tablas

- Toda figura y toda tabla se menciona en el texto antes de aparecer. Si no se menciona, sobra.
- El pie de tabla va arriba; el de figura, abajo. La plantilla ya lo hace.
- **Una tabla sin pie no entra en el índice de tablas**, que el Anexo III exige. El pie se escribe en la línea siguiente a la tabla, empezando con dos puntos:

  ```markdown
  | Garantía | Qué prueba |
  |:---------|:-----------------------|
  | …        | …                      |

  : Lo que la tabla muestra.
  ```

- **El ancho de las columnas sale de la cantidad de guiones del separador**, en proporción. Una columna `#` con seis guiones y una de texto con cincuenta quedan en esa relación. Sin eso, pandoc las reparte en partes iguales y una tabla con una columna angosta y otra larga se lee mal.
- Para referirse a una tabla por su número, se le pone etiqueta y se la cita:

  ~~~markdown
  Como muestra la `#ref(<tbl-defectos>)`{=typst}, …

  ```{=typst}
  <tbl-defectos>
  ```
  ~~~
- Los diagramas van vectoriales. Los diagramas en texto del repositorio sirven en una terminal, no en una hoja A4.
- El pie dice qué hay que mirar, no repite el título de la sección.

## Código

El código se incluye solo cuando **el argumento depende de esos bytes concretos**: una firma, un formato, un hash que hay que poder reproducir. En cualquier otro caso se describe.

Máximo orientativo: veinte líneas. Si hace falta más, va al anexo y en el cuerpo queda la referencia.

## Citas

Se cita con `[@clave]` contra `referencias.bib`, en estilo IEEE. Una entrada que no se cita en el cuerpo no pertenece a la bibliografía: el criterio ya se aplicó al recortar la propuesta y se sostiene acá.

## Extensión orientativa

| Parte | Páginas |
|---|---|
| Introducción | 4 a 6 |
| Parte I — Marco teórico-conceptual | 25 a 35 |
| Parte II — Desarrollo | 35 a 50 |
| Parte III — Resultados | 30 a 40 |
| Conclusiones | 4 a 6 |

Son orientaciones, no cuotas. Pero si la Parte II se acerca al doble de la Parte III, el documento se convirtió en el manual del sistema, que es el riesgo declarado en el plan.

## Lo que no se hace

- **No se copia del README.** Los ítems 5, 7 y 8 están en estado B: reescritura en registro académico, no traslado.
- **No se describe un módulo porque existe.** Cada capítulo sostiene un argumento; lo que no lo sostiene va al anexo o se va.
- **No se esconde un resultado incómodo.** H3 se confirma con dos calificaciones y las dos se escriben. Una hipótesis que solo puede confirmarse no es una hipótesis.
