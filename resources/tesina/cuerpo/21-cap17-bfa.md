# Anclaje en Blockchain Federal Argentina: evaluación comparativa

Este capítulo contrasta la segunda hipótesis del trabajo:

> La Blockchain Federal Argentina es una red de anclaje técnicamente viable para credenciales académicas emitidas por una universidad pública, equivalente en garantías a una red Ethereum pública para este caso de uso, y sin costo de adquisición de gas para la institución emisora.

La hipótesis se confirma, y su enunciado resiste una precisión que conviene hacer de entrada porque el asunto suele enunciarse mal: las transacciones de BFA **no son gratuitas**, sino que consumen gas como en cualquier red compatible con la máquina virtual de Ethereum. Lo que la red hace es aprovisionarlo a las entidades registradas, y por eso la hipótesis habla de **costo de adquisición** y no de costo de transacción. Esa diferencia es la que este capítulo mide.

Hay además una contrapartida: elegir BFA cuesta hoy la verificación por herramientas estándar, según lo establecido en el capítulo anterior.

Entre medio, la medición arrojó dos resultados que no estaban previstos: dónde se va realmente el tiempo de una emisión, y dos parámetros del sistema que no sobreviven al cambio de cadena.

## Diseño del experimento

El criterio de contrastación declarado en la propuesta pide completar el ciclo de emisión, anclaje, consulta y verificación sobre BFA, y documentar comparativamente **costo, latencia de confirmación y disponibilidad de consulta** frente a una red Ethereum pública.

Tres hechos del código, verificados antes de diseñar nada, determinaron la forma del experimento.

**La transacción de anclaje es idéntica en ambas redes.** El emisor arma un envío a sí mismo, de valor cero, cuyo campo de datos es la raíz de Merkle: treinta y dos bytes. Mismo remitente, mismo destinatario, misma carga. Las redes quedan así directamente comparables, porque la única variable que cambia es la red.

**Solo la raíz llega a la cadena, cualquiera sea el tamaño del lote.** De ahí se desprende la predicción central: el gas debería ser constante, y el costo por credencial debería decaer en proporción inversa al tamaño del lote.

**La confirmación se detecta por sondeo cada cinco segundos.** Eso cuantiza lo que el sistema observa, y obliga a medir dos latencias distintas: la de la cadena, tomada del sello de tiempo del bloque, y la que el sistema percibe. Medir el bloque, y no el momento en que nuestro código se entera, es lo que permite separar la red del artefacto de instrumentación.

Las predicciones se fijaron de antemano, cada una con su condición de falsación.

| Predicción | Cómo se falsa |
|:------------------------------------------------------------|:--------------------------------------------------|
| El gas consumido es independiente del tamaño del lote | Si crece con el lote, el anclaje por lotes no hace lo que dice |
| El costo por credencial decae hiperbólicamente | Si no decae, el diseño por lotes no aporta nada |
| El gas se consume en ambas redes, pero su costo de adquisición para la institución es nulo en BFA | Si la Universidad tuviera que comprar gas para operar en BFA, la ventaja institucional desaparece |
| La latencia de confirmación de BFA es menor o comparable a la de Sepolia | Si BFA fuera mucho más lenta, sería un costo a declarar |
| El procesamiento previo al anclaje no crece de forma apreciable con el lote | Si creciera, el cuello de botella estaría en nuestro código y no en la red |

: Predicciones fijadas antes de medir, con su condición de falsación.

```{=typst}
<tbl-predicciones>
```

Las variables independientes fueron la red —BFA en el nodo de la Universidad, y Sepolia— y el tamaño de lote, con valores de 1, 10, 50 y 100 certificados. Sepolia se midió con **dos proveedores de acceso independientes**, uno público y gratuito y otro comercial, para poder separar lo atribuible a la red de lo atribuible al punto de acceso. Las corridas se intercalaron entre redes para que una congestión momentánea no se concentrara en una sola condición.

## Instrumentación y método

La medición no modificó el sistema. Todo se obtiene desde afuera: el reloj del instrumento marca el envío del lote, el sondeo del punto de acceso público marca la visibilidad, y el recibo de la transacción y el bloque aportan gas, precio y sello de tiempo. Se registran además la versión del repositorio y la configuración completa de cada corrida.

Esa última precaución no fue ceremonial. El instrumento tuvo dos defectos, ambos detectados durante la campaña, y ambos afectan la lectura de los datos crudos.

**La espera de cola contaminaba la medición.** El consumidor drena mensajes hasta llenar el lote o agotar un tiempo de espera. Si se envían menos mensajes de los que el lote admite, espera igual por mensajes que nunca llegan. Una prueba de humo con un solo certificado arrojó 34,48 s entre envío e inclusión en bloque, de los cuales unos treinta eran espera de cola y unos cuatro y medio el anclaje real. Es configuración, no red, y contamina cualquier comparación entre cadenas. Se corrigió fijando el tamaño de lote del consumidor por encima del lote mayor bajo prueba, y cada corrida registra desde entonces esos dos parámetros, de modo que la contaminación sea verificable y no hay que confiar en que no ocurrió.

**El paginado del sondeo era inestable.** El instrumento recorría los certificados emitidos en un orden que cambiaba al insertarse filas nuevas. Se corrigió filtrando por una marca única de corrida.

Un tercer punto, este metodológico, merece contarse porque es la razón de ser del protocolo. Una lectura temprana de los datos concluyó que la latencia del sistema crecía linealmente con el tamaño del lote, a partir de **una sola corrida** de cincuenta certificados que había arrojado 152 s de trabajo posterior al bloque. Con cinco repeticiones, la mediana de esa misma celda es 8,63 s, y la de cien certificados, 7,78 s. Aquel valor era atípico, casi con certeza la corrida en la que se agotaba el gas. La conclusión estructural extraída de un punto único era simplemente falsa, y es exactamente el error que las repeticiones existen para evitar. Queda consignada porque una campaña de medición que solo reporta lo que confirmó no informa sobre su propia confiabilidad.

## Costo del anclaje

El gas consumido es el mismo para un lote de uno y para uno de cien, y en todas las corridas se emitió **una sola transacción**. La primera predicción se confirma en toda la escala.

Se observaron exactamente dos valores por red, y la diferencia entre ellos no es ruido: depende de cuántos bytes nulos contenga la raíz de Merkle de ese lote, porque un byte nulo se cobra más barato que uno no nulo. Esa aritmética permite identificar con precisión el conjunto de reglas de cada cadena.

| Red | Gas observado | Descomposición | Conjunto de reglas |
|:--------------------|:------------------|:-------------------------------|:-----------------------|
| BFA — nodo UNQ | 23.176 · 23.112 | 21.000 + 32×68 · 21.000 + 31×68 + 4 | Anterior a Istanbul |
| Sepolia | 22.280 · 22.250 | 21.000 + 10×128 · 21.000 + 10×125 | Piso de EIP-7623 |

: Gas por anclaje y el conjunto de reglas de EVM que cada valor identifica.

```{=typst}
<tbl-gas>
```

Los valores de BFA ajustan a 68 gas por byte de datos no nulo, que es la regla vigente en Ethereum **antes de Istanbul**, en 2019. Los de Sepolia ajustan al piso introducido por EIP-7623, que cobra diez unidades por *token*, contando cada byte no nulo como cuatro. Ninguna de las dos descomposiciones deja resto. El nodo de BFA opera, por lo tanto, con un conjunto de reglas anterior a Istanbul, y la misma transacción le cuesta un 4 % más de gas que en Sepolia.

Esa diferencia es lo único que separa a las dos redes en materia de costo, y no distingue a una de otra para este caso de uso.

Lo que sí cambia con el tamaño del lote es el costo **por credencial**, y cambia exactamente como predice el anclaje por lotes.

![Costo por credencial según el tamaño del lote, en ejes logarítmicos. La línea de trazos marca la pendiente −1, el decaimiento ideal. Mediana de cinco repeticiones por punto, sobre BFA.](figuras/e2-costo-por-credencial.svg){width=100%}

```{=typst}
<fig-costo>
```

La caída es de 23.176 a 231,8 gas por credencial entre un lote de uno y uno de cien: un factor de cien exacto para un lote cien veces mayor. En ejes logarítmicos el decaimiento hiperbólico es una recta de pendiente −1, y los cuatro puntos medidos caen sobre ella. La segunda predicción se confirma con precisión aritmética.

### Qué paga realmente la institución

La tercera predicción es la que exige más cuidado al enunciarse, y el capítulo 6 ya fijó los términos.

Las transacciones de BFA **no son gratuitas**. Consumen gas, el recibo lo registra, y la dirección emisora necesita saldo para operar —el sistema, de hecho, comprueba ese saldo antes de cada anclaje—. Lo que hace que se hable de transacciones sin costo es otra cosa: **BFA aprovisiona el gas a las cuentas registradas**, de modo que la institución no tiene que adquirirlo. La magnitud relevante no es el precio de la transacción sino el costo de adquisición, y ese sí es nulo. La predicción, así enunciada, se confirma.

La distinción no es un tecnicismo. Decir que no hay costo oculta el mecanismo del que depende la ventaja, y un mecanismo que se desconoce no se puede evaluar ni exigir.

Sobre ese mecanismo el experimento arrojó un hallazgo que debilita parcialmente la comodidad de la conclusión. En la red de pruebas de BFA **el gas no se repone automáticamente**: la cuenta emisora se agotó durante esta campaña y hubo que solicitar reposición al soporte técnico de la red, con la interrupción consiguiente. Existe la referencia informal de que en la red productiva el aprovisionamiento a las entidades registradas sí es automático, lo cual convertiría la dependencia observada en un artefacto del entorno de pruebas. Pero esa referencia no tiene fuente escrita, y mientras no la tenga el trabajo reporta únicamente lo observado y declara el resto como no verificado.

## Latencia de confirmación

Aquí la comparación deja de ser simétrica, y el hallazgo no está en el valor típico sino en su dispersión.

![Tiempo entre el envío del lote y su inclusión en bloque, en escala logarítmica. Caja: rango intercuartil, con la mediana en línea gruesa; bigotes al mínimo y al máximo. Cada punto es una corrida.](figuras/e2-latencias.svg){width=100%}

```{=typst}
<fig-latencias>
```

| Red / proveedor | n | mín | Q1 | mediana | Q3 | máx | máx/mediana |
|:------------------------|---:|----:|----:|--------:|----:|-----:|------------:|
| BFA — nodo UNQ | 20 | 2,97 | 4,86 | **5,89** | 7,21 | **8,90** | **1,5×** |
| Sepolia — publicnode | 16 | 6,47 | 7,70 | **11,25** | 12,43 | **48,88** | **4,3×** |
| Sepolia — Infura | 18 | 4,12 | 7,88 | **8,09** | 8,40 | **99,98** | **12,4×** |

: Distribución del tiempo hasta la inclusión en bloque, en segundos. Cuantiles por interpolación lineal entre órdenes.

```{=typst}
<tbl-latencias>
```

La mediana de Sepolia es coherente con su tiempo de bloque, medido en 12,00 s a partir de los sellos de tiempo de la cadena —una magnitud que no depende del punto de acceso—. BFA, con bloques más frecuentes, tiene una mediana de 5,89 s. La cuarta predicción se confirma: BFA no es más lenta.

Pero comparar medianas desaprovecha lo que los datos muestran. **El peor caso de BFA es una vez y media su valor típico; el de Sepolia, entre cuatro y doce veces.** Dieciséis de las dieciocho corridas con el proveedor comercial cayeron entre cuatro y once segundos, y dos tardaron setenta y cien. Una red pública compartida introduce competencia por la inclusión en bloque que una red federada de prueba de autoridad no tiene, y esa competencia no se manifiesta en el valor central sino en la cola.

Esta es también la razón por la que la figura muestra todas las corridas en lugar de un percentil. Con dieciséis a veinte muestras y valores tan dispersos, un percentil aislado no es sólido: en la serie del proveedor comercial, el percentil noventa salta de 11,03 s a 70,21 s según cómo se redondee el índice, por el corrimiento de una sola posición. Publicar la serie completa evita presentar como estadístico lo que es un accidente del redondeo.

### Una hipótesis alternativa, descartada

Cabía sospechar que la cola larga viniera del punto de acceso gratuito y no de la red. **Los datos la refutan.** El proveedor comercial mejora la mediana —8,09 s frente a 11,25 s— pero tiene un peor caso mayor: 99,98 s frente a 48,88 s. Dos proveedores de naturaleza distinta exhiben el mismo patrón, de modo que la dispersión es una propiedad de Sepolia y no del punto de acceso. Esa era la razón de medir con dos proveedores, y el diseño rindió: sin el segundo, la explicación más cómoda habría quedado en pie sin ser puesta a prueba.

## Dónde se va el tiempo

Una expectativa razonable antes de medir era que canonicalizar cien documentos en URDNA2015, hashearlos y construir el árbol de Merkle dominara el tiempo de una emisión. **Los datos la refutan por completo.** El tiempo hasta el bloque no crece con el lote; la mediana incluso baja, de 6,88 s para lotes de uno a 4,91 s para lotes de cien.

Midiendo dentro del emisor, con su propio cargador de documentos:

| Lote | Canonicalización | Hash | Merkle | Total local | Por certificado | % del tiempo total |
|------:|-------------------:|----------:|----------:|-------------:|----------------:|-------------------:|
| 1 | 1,0 ms | 0,01 ms | 0,00 ms | 1,0 ms | 1,00 ms | 0,0 % |
| 10 | 7,9 ms | 0,01 ms | 0,02 ms | 7,9 ms | 0,79 ms | 0,1 % |
| 50 | 31,0 ms | 0,03 ms | 0,02 ms | 31,0 ms | 0,62 ms | 0,6 % |
| 100 | 48,9 ms | 0,05 ms | 0,04 ms | 49,0 ms | 0,49 ms | 1,4 % |
| 500 | 229,9 ms | 0,24 ms | 0,19 ms | 230,3 ms | 0,46 ms | 4,4 % |

: Desglose del procesamiento local previo al anclaje, medido dentro del emisor.

```{=typst}
<tbl-local>
```

Tres lecturas. La **canonicalización es prácticamente todo el costo local**, más del 99 %: el hashing y el árbol de Merkle son irrelevantes, 0,24 y 0,19 milisegundos para quinientos certificados. El costo por certificado **baja con la escala**, de 1,00 a 0,46 ms, por amortización de la sobrecarga fija. Y ni siquiera quinientos certificados mueven la aguja: 230 ms de trabajo local frente a unos cinco segundos de espera de la red.

En régimen, el sistema dedica a lo sumo el 1,4 % del tiempo a su propio trabajo. El 98,6 % restante es esperar a que la red produzca un bloque. La quinta predicción se confirma, y el resultado tiene una consecuencia práctica: **optimizar el procesamiento local no serviría de nada**; el único margen está en la red y en cómo se espera a ella.

### Un caché que no persiste

Hay una salvedad detrás de ese «en régimen». La primera canonicalización de cada proceso cuesta entre 670 y 840 ms; las siguientes, entre medio milisegundo y uno. Un factor de mil. La diferencia no es cómputo: es la descarga por HTTP de los vocabularios JSON-LD que el certificado declara.

El emisor resuelve esto con un cargador de documentos propio que consulta tres niveles —memoria del proceso, archivo en disco y descarga— y promueve a memoria lo que descarga, de modo que cada vocabulario se descargue una sola vez. **El nivel de disco, sin embargo, nunca se escribe.** El cargador lee de ahí si encuentra el archivo, pero lo descargado se guarda únicamente en memoria, y el directorio correspondiente tampoco está montado de forma persistente, así que aun poblado no sobreviviría a una recreación del contenedor.

La consecuencia es que **cada reinicio del emisor vuelve a pagar la descarga, y la primera emisión posterior depende de que dos servidores externos respondan.** Durante estas mediciones una emisión falló exactamente por eso. Precargar los vocabularios en la imagen eliminaría la dependencia. Es una mejora identificada, no un bloqueo, pero conviene registrarla: un sistema que se presenta como verificable sin intermediarios no debería depender de un servidor ajeno para emitir.

## Dos valores que no cruzan de cadena

El resultado más útil de la campaña no fue una medición sino un defecto que solo se manifiesta al cambiar de red, y que reproduce dos veces el mismo error de diseño: **un umbral absoluto calibrado contra una cadena rápida**.

### El tiempo de espera y el anclaje huérfano

Seis corridas quedaron contabilizadas como fallidas: cuatro con un proveedor y dos con el otro. **Ninguna falló en la red.** Las transacciones se verificaron en la cadena, en bloques identificados y con estado exitoso.

Lo que ocurrió es que el sistema abandona la espera de confirmación a los 120 s, un umbral que la dispersión de Sepolia supera. Pero el envío ocurre en una etapa anterior, y la llamada que lo realiza retorna apenas el nodo acepta la transacción. **Cuando el tiempo de espera expira, la escritura ya se produjo y es irreversible.** Cada ocurrencia consume el gas, deja la raíz de Merkle anclada de forma permanente y descarta los certificados, que van a parar a una cola de fallidos.

El resultado es un **anclaje huérfano**: una prueba criptográfica en la cadena que no respalda ningún certificado emitido. Reprocesar esos mensajes ancla el mismo contenido por segunda vez y paga el gas otra vez.

El defecto de fondo es que el sistema trata *«todavía no sé»* como *«falló»*. Con bloques de cinco segundos en BFA los 120 s no se alcanzan nunca, y por eso el problema permaneció invisible durante todo el desarrollo. Aparece al cambiar de red, que es precisamente lo que este experimento hace.

### El umbral de saldo

El mismo patrón, en otro parámetro. El sistema exige un saldo mínimo fijado como valor absoluto, que no se deriva del costo real de la transacción. En BFA equivale a unos cuatro anclajes de margen; en la red principal de Ethereum, con precios de gas normales, no alcanzaría para uno solo, y el sistema quedaría bloqueado sin diagnóstico claro.

Ambos parámetros tienen la misma corrección conceptual: **expresarlos en unidades de la cadena en la que corren** —tiempos de bloque, anclajes de margen— en lugar de en segundos y en unidades de moneda. Y, en el caso del tiempo de espera, dejar el lote en reconciliación pendiente en vez de descartarlo, ya que la transacción puede confirmarse después.

## Disponibilidad de consulta

La última dimensión que el criterio de contrastación exige es la disponibilidad: de nada sirve anclar en una red que después no se puede consultar.

| Métrica | Valor |
|:-----------------|------:|
| Muestras | 200 |
| Errores | **0 — 0,0 %** |
| Latencia mediana | 90,6 ms |
| Latencia p95 | 111,1 ms |
| Latencia máxima | 221,1 ms |

: Disponibilidad del nodo BFA de la Universidad: 200 consultas consecutivas de la transacción de anclaje.

```{=typst}
<tbl-disponibilidad>
```

Disponibilidad total y latencia estable: el percentil noventa y cinco supera a la mediana en apenas veinte milisegundos. La consulta de una credencial anclada es viable en línea, sin necesidad de caché intermedia.

El alcance de esta medición hay que declararlo: se midió el nodo BFA que opera la Universidad, no la red BFA en su conjunto.

El ciclo completo que la hipótesis exige quedó cerrado sobre un certificado emitido y anclado en BFA durante la campaña: verificación **válida, quince pasos sobre quince**, en unos dos segundos. Revocado el mismo certificado, la reverificación pasó a inválida sin ninguna transacción en la cadena, que es como debe funcionar. Ese mismo ensayo expuso el problema de las dependencias del grafo de verificación que el capítulo anterior consigna como deuda conocida.

Queda una ausencia que afecta a la verificabilidad por terceros y que el trabajo no puede resolver: **no consta que BFA ofrezca un explorador de bloques público** para la red de pruebas. Un tercero sin acceso al nodo institucional debería poder confirmar la transacción de anclaje por su cuenta, y hoy no hay constancia de que pueda.

## Amenazas a la validez

| Amenaza | Tratamiento |
|:-------------------------------------|:--------------------------------------------------|
| El nodo BFA es dedicado de la Universidad y Sepolia es una red pública compartida: no compiten en igualdad de condiciones | Se declara. No se comparan dos redes en abstracto sino las dos opciones de acceso realmente disponibles, que es la decisión que el trabajo debe fundamentar |
| Un solo nodo no representa a la red BFA | Se declara el alcance: se mide el acceso disponible, no la red completa |
| Congestión momentánea de Sepolia | Corridas intercaladas entre redes y repetidas; se reporta la distribución completa, no el promedio |
| El costo en Sepolia es en unidades de prueba, sin valor de mercado | Por eso se reporta el **gas**, que es la magnitud física de la que el precio deriva |
| Muestra chica y muy dispersa | Cinco repeticiones por celda, y se publica la serie completa en lugar de percentiles aislados, que con este tamaño no son estables |
| Las mediciones son anteriores a las correcciones de interoperabilidad del capítulo 16 | Están fechadas y documentadas. Las correcciones son posteriores y no alteran las magnitudes medidas, que son de red y no de contenido del documento |
| El aprovisionamiento de gas en la red productiva es referido, no observado | Se reporta únicamente lo observado en la red de pruebas y se declara el resto como no verificado |

: Amenazas a la validez del experimento de anclaje y su tratamiento.

```{=typst}
<tbl-amenazas-e2>
```

## Discusión

La hipótesis afirmaba que BFA es equivalente en garantías a una red Ethereum pública para este caso de uso. La evidencia la respalda y la precisa en tres puntos.

**En costo de gas son equivalentes.** La diferencia del 4 % se explica íntegramente por el conjunto de reglas de cada cadena y no distingue a una de otra para este uso.

**En previsibilidad, BFA es superior.** Un peor caso de una vez y media el valor típico, frente a entre cuatro y doce veces. Para emisión institucional de credenciales —donde hay una persona esperando que un trámite concluya— la previsibilidad pesa más que la mediana: un trámite que casi siempre tarda seis segundos y a veces cien es peor que uno que siempre tarda nueve.

**En modelo de acceso al gas son cualitativamente distintas.** BFA lo aprovisiona a las entidades registradas, y eso elimina un requisito que no es técnico sino administrativo: que una universidad pública adquiera y custodie criptomoneda para operar.

Como red de anclaje, entonces, **BFA no es solo viable: para este caso de uso es preferible.**

Esa conclusión es sobre el anclaje, y arrastra una contrapartida que corresponde declarar junto a ella y no en una nota al pie. Un certificado anclado en BFA no es verificable hoy por una herramienta Blockcerts estándar —no por el certificado, cuya interoperabilidad quedó demostrada en el capítulo anterior, sino porque el verificador no tiene forma de consultar la red—. **La disyuntiva, formulada con precisión: la Universidad elige entre una red que le conviene operativamente y una que sus contrapartes pueden verificar sin configuración previa.** El trabajo la declara en lugar de disolverla, y el capítulo anterior identifica la vía acotada para eliminarla.

Queda, por último, un resultado que el experimento no buscaba y que probablemente sea el más transferible. Los dos defectos de portabilidad —el tiempo de espera y el umbral de saldo— llevaban todo el desarrollo sin manifestarse, porque ambos estaban calibrados, sin que nadie lo decidiera explícitamente, contra las propiedades de la única cadena en la que el sistema había corrido. **Medir contra una segunda red no sirvió solo para comparar: sirvió para descubrir qué partes del sistema habían absorbido en silencio los supuestos de la primera.** Es el mismo mecanismo que el capítulo anterior encontró en la interoperabilidad, aplicado a la infraestructura en lugar de al formato.
