# Interoperabilidad con el ecosistema Blockcerts

> **Fuente.** `resources/E1_interoperabilidad.md` (4.141 palabras) y la evidencia de `resources/e1/`. Estado C: el material está, hay que escribirlo. **Este capítulo se escribe primero** — es el más denso en evidencia y fija el patrón de los otros dos.
>
> **Hipótesis contrastada:** H1. Resultado: confirmada en ambas direcciones, tras corregir cinco defectos.

## Diseño del experimento

> **Pendiente.** La pregunta: ¿un certificado emitido por UNQ-Cert es verificable por herramientas que no sabían de su existencia? Por qué se prueba en las dos direcciones y no solo en una.

## Material y método

> **Pendiente.** Versiones de las herramientas, certificados de muestra, red de anclaje, qué se consideró éxito.

## Dirección A: certificado del emisor original verificado por UNQ-Cert

> **Pendiente.** Resultado y, sobre todo, la corrección al método: la primera pasada no fue una prueba fiel y por qué.

## Dirección B: certificado de UNQ-Cert verificado por herramientas del ecosistema

> **Pendiente.** La dirección que importa y la que falló.

## Los cinco defectos

> **Pendiente.** Tabla con defecto y método de detección. El hallazgo metodológico está en la columna del método: cada defecto apareció con una técnica distinta —leer el código, ejecutar la biblioteca, abrirla en un navegador— y ninguna sola los habría encontrado todos.

## El defecto 3 como vulnerabilidad

> **Pendiente.** Sección propia: `credentialStatus` quedaba fuera del hash anclado, de modo que el estado de revocación era alterable sin romper la prueba de integridad. Incluir la demostración: el mismo certificado con dos índices distintos y una URL de atacante produce el mismo hash. Consecuencia de alcance institucional: los certificados ya emitidos llevan el defecto horneado y la corrección no es retroactiva.

## Correcciones y verificación posterior

> **Pendiente.** Qué se cambió en cada servicio y cómo se verificó que quedó corregido.

## El costo de interoperabilidad de anclar en BFA

> **Pendiente.** Resultado verificado y matizado: el enum de redes soportadas es cerrado, ningún explorador público conoce BFA, y el nodo exige una cabecera que el consultor genérico no envía. No es insalvable: tres contribuciones aguas arriba lo resuelven, y la más valiosa —cabeceras HTTP configurables— ni siquiera es específica de BFA.

## Amenazas a la validez

> **Pendiente.** Qué podría invalidar la conclusión.

## Discusión

> **Pendiente.** Qué significa el resultado para la hipótesis y para la institución.
