Es un ejercicio de backend autocontenido: construir un pequeño worker de procesamiento de documentos. No necesitas credenciales, cuentas, ni configurar nada externo — todo lo que requieres está en el documento.

Un par de cosas que vale la pena resaltar:

- Está pensada para tomar alrededor de 4 horas. No buscamos un sistema completo ni pulido, sino buenas decisiones bajo esa restricción. Saber dónde parar es parte de lo que evaluamos.
- Tienes 2 días para entregarla, así que organízala con calma según tu disponibilidad.
- Además del código, pedimos un archivo breve (`DECISIONS.md`) donde nos cuentes tu razonamiento. Esa parte nos importa tanto como el código.

Si algo no queda claro, asume algo razonable, anótalo y sigue adelante — no penalizamos un supuesto bien razonado. Y por supuesto, si tienes dudas sobre la logística (no sobre cómo resolverla), escríbeme sin problema.

Quedo atento a tu entrega. ¡Éxitos!


# Prueba Técnica — Trabajo en Casa
**Tiempo estimado:** ~4 horas
**Plazo de entrega:** 2 días desde que recibes este documento  
**Formato:** Un repositorio git (enlace de GitHub/GitLab o un zip) con tu código y un archivo `DECISIONS.md`

> **Sobre el límite de tiempo:** No buscamos un sistema pulido ni completo. Buscamos buenas decisiones bajo una restricción real. Si te encuentras dedicando más de ~4 horas, detente y escribe qué habrías hecho a continuación. Saber dónde parar es parte de lo que estamos evaluando.

---

## Contexto

Construimos sistemas de backend que procesan documentos a través de flujos de trabajo automatizados de varios pasos. Los documentos llegan de forma continua, cada uno debe pasar por una secuencia de pasos de procesamiento, algunos de esos pasos llaman a servicios externos poco confiables, y **el mismo documento nunca debe procesarse dos veces**. Las personas que operan el sistema en el día a día no son ingenieros.

Serías una de las dos personas técnicas del equipo. Esta prueba es una versión pequeña y autocontenida del tipo de problema que tendrías a tu cargo de principio a fin.

---

## La prueba

Construye un **worker de procesamiento de documentos**: un servicio que toma documentos de una cola, ejecuta cada uno a través de una secuencia fija de pasos de procesamiento, y registra el resultado — de forma correcta y exactamente una vez, incluso cuando algo falla.

Puedes construir esto como un proceso de larga ejecución, una CLI que invocas, una librería pequeña con un script de demostración — la forma que consideres correcta. **No se requiere ningún framework en particular, ni un servidor web, ni una interfaz gráfica.** La librería estándar es suficiente; puedes usar dependencias pequeñas si se justifican.

### El pipeline de procesamiento

Cada documento pasa por estos tres pasos **en orden**:

1. **`extract`** — llama a un servicio externo de extracción (incluido como stub abajo) que retorna datos estructurados a partir del documento. Este paso es **seguro de reintentar** — llamarlo dos veces con la misma entrada es inofensivo.

2. **`enrich`** — un paso de cómputo local que toma los datos extraídos y deriva algunos campos. Función pura, nunca falla. (Manténlo trivial — existe solo para que el pipeline tenga más de un paso. Una transformación simple es suficiente.)

3. **`deliver`** — llama a un servicio externo de entrega (stub incluido) que registra el resultado final en un sistema downstream. Este paso **NO es seguro de reintentar a ciegas** — llamarlo dos veces puede crear un registro duplicado en el sistema downstream. Debes manejar esto.

### Los stubs de los servicios externos

Revisar archivo stubs.py

### Requisitos funcionales

1. **Resultado exactamente una vez.** Un documento dado debe resultar en exactamente una entrega exitosa, sin importar cuántas fallas transitorias ocurran en el camino ni cuántas veces se intente procesarlo.

2. **Capacidad de reanudar (resumability).** Si el worker se cae (simúlalo como quieras — por ejemplo, matando el proceso a mitad de ejecución), reiniciarlo no debe volver a entregar documentos que ya se entregaron, y debe terminar los documentos que quedaron a medias.

3. **Política de reintentos.** Las fallas transitorias deben reintentarse; las fallas permanentes no. Un documento que no puede completarse debe terminar en un estado de falla claramente identificable — no descartarse en silencio, ni reintentarse para siempre.

4. **Capacidad de inspección.** Un operador debe poder responder, para cualquier documento: ¿en qué estado está, en qué paso va, y si falló, por qué? Esto no requiere una interfaz gráfica — una función, un comando de CLI, o una consulta documentada es suficiente. Solo hazlo real.

5. **Demuestra que funciona.** Incluye una forma de ejecutar todo el flujo contra un lote de, digamos, 20 documentos y mostrar el resultado. Incluye pruebas para las partes que consideres más importantes de hacer bien.

### Lo que se deja sin especificar a propósito

Algunas cosas arriba son intencionalmente vagas. Decídelas tú mismo, y escribe qué decidiste y por qué (en `DECISIONS.md`). Nos interesan las decisiones que tomas donde no te dimos la respuesta.

## Qué valoramos

Para que aproveches bien tus 4 horas, te decimos con franqueza qué nos importa, en orden aproximado:

- **Criterio** — ¿Dedicaste tu tiempo a lo que importa (correctitud, garantías de procesamiento) en lugar de a pulir detalles? ¿Tu manejo de reintentos y fallas es sólido y bien razonado?
- **Autonomía** — ¿Tomaste decisiones sensatas sobre las partes no especificadas, en lugar de adivinar a ciegas o quedarte paralizado? ¿Las preguntas en tu `DECISIONS.md` son las preguntas correctas — las que un buen ingeniero hace antes de construir?
- **Ejecución técnica** — ¿Realmente funciona? ¿Las garantías se sostienen ante caídas y reintentos, o solo en el happy path? ¿Las pruebas verifican comportamiento que importa?
- **Comunicación** — ¿Es `DECISIONS.md` claro y honesto? ¿Podría un compañero leerlo y entender tu razonamiento sin que tú estés en la sala?

Una solución que funciona y es simple, con buen criterio, vale más que una ambiciosa que está sutilmente rota. Preferimos ver pocas cosas bien hechas que muchas a medias.

---

## Entrega

Un enlace git o un zip con tu código y `DECISIONS.md`. Dinos cómo ejecutarlo en una o dos líneas. Si algo no queda claro, asume algo razonable, anótalo, y continúa — no penalizamos un supuesto bien razonado.

---

*Confidencial — por favor no compartir ni distribuir*
prueba_tecnica_kausai_ES.md
Mostrando prueba_tecnica_kausai_ES.md.