# La implementación de la revocación

> Precisión que hay que sostener en todo el capítulo: **no existe un documento de lista almacenado**. Se construye y se firma en cada pedido a partir del estado relacional.

## Modelo relacional del estado

> **Pendiente.** Dónde vive realmente el estado de revocación.

## Asignación de posiciones

> **Pendiente.** Cómo se asigna un índice a cada credencial y por qué la posición es absoluta —de ahí que agrandar la lista no invalide nada ya emitido.

## Construcción y firma bajo demanda

> **Pendiente.** El recorrido: consulta al estado, armado del bitmap, compresión, codificación, firma, respuesta.

## Publicación y consumo

> **Pendiente.** El punto de acceso público y qué necesita un verificador ajeno para consumirlo, CORS incluido.

## Migración de la suite de firma

> **Pendiente.** Por qué se migró a `EcdsaSecp256k1Signature2019`: no fue una mejora sino un requisito de interoperabilidad, descubierto en el capítulo 16.
