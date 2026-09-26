# Anclaje en Blockchain Federal Argentina: evaluación comparativa

> **Fuente.** `resources/E2_protocolo.md` (4.594 palabras), `scripts/e2_measure.py`, ocho archivos de mediciones en `resources/e2/`. Estado C.
>
> **Hipótesis contrastada:** H2. Resultado: confirmada con un matiz que hay que declarar, no esconder.

## Diseño del experimento

> **Pendiente.** Las tres dimensiones que pide el criterio de contrastación de la propuesta: costo, latencia de confirmación y disponibilidad de consulta.

## Instrumentación y método de medición

> **Pendiente.** El instrumento de medición, qué registra cada corrida y cómo se aislaron las corridas entre sí. Documentar acá los dos defectos del instrumento que hubo que corregir —contaminación del tiempo de espera entre corridas y paginado inestable— porque afectan la lectura de los datos crudos.

## Costo

> **Pendiente.** El resultado central: el gas es constante con independencia del tamaño del lote, de modo que el costo por credencial decae dos órdenes de magnitud. Explicar por qué: un lote es siempre una sola transacción.

## Latencia de confirmación

> **Pendiente.** Medianas y máximos de las dos redes. El hallazgo no es la mediana sino la dispersión: la red pública tiene una cola larga que la federada no tiene.
>
> **Advertencia metodológica que hay que contar.** La primera lectura concluyó latencia lineal en el tamaño del lote a partir de una sola corrida. Con repeticiones, la mediana desmintió la conclusión: el valor extremo venía de una corrida con gas agotado. Vale la pena narrarlo: es una lección sobre medir una sola vez.

## Disponibilidad de consulta

> **Pendiente.** Qué se puede consultar en cada red y con qué herramientas.

## Amenazas a la validez

> **Pendiente.** Red de prueba y no de producción, una sola ubicación de medición, ventana temporal acotada.

## Discusión

> **Pendiente.** Como red de anclaje, BFA no solo es viable: para este caso de uso es preferible. El matiz que va inmediatamente después: hoy esa elección cuesta interoperabilidad, por lo dicho en el capítulo 16.
