## DECISIONS.md — la parte escrita

Decidi construir mi worker usando CLI con argpase, consume menos recursos que un proceso de larga ejecucion, es efimero, limpio, es mas flexible, puedo modificar parametros desde la terminal sin necesidad de modificar el codigo, y no necesito usar ninguna libreria externa, la unica libreria externa que decidi incluir fue pytest.

decidi que mi enrich fuera el iva de las facturas porque tecnicamente cumple con los criterios que necesitamos, es decir, un computo local, sencillo y nunca falla, tambien porque es un dato que puede no ser trivial para las empresas, teniendo en cuenta el contexto de kausai


## El problema de correctitud más difícil de esta prueba, y cómo lo resolviste
( Sé específico sobre el escenario de falla del que te estabas defendiendo.)

El problema mas dificil de manejar es la caida del proceso justo despues de que deliver_service retorna con exito, pero antes de que save_state escriba en states.json, porque al reiniciar, el documento sigue teniendo el estado extracted y el sistema intentaria entregarlo de nuevo, creando un duplicado.

Para resolver el problema tenemos la idempotency key, antes de llamar a deliver_service por primera vez, la key ya esta en states.json junto con elpayload en el paso extracted, si el proceso se cae y se reinicia, el load_state() recupera exactamente esa misma key y la reenvia al servicio, el servicio reconoce la key y devuelve el resultado original sin registrar un duplicado y el documento termina en delivered sin haberse entregado dos veces.


## Qué decidiste deliberadamente NO construir, y por qué.

Anadi una funcion llamada enrich la cual me devuelve el iva asumiendo que siempre es el 16% del precio total, el amount en la funcion extract service siempre es 0, decidi no modificar el valor porque explicitamente dice en la prueba que no es necesario y preferi concentrarme en lo mas relvante. Esto implica que los valores del iva siempre seran 0.0 porque los datos vienen del archivo stubs.py

Anadi los estados que se guardan en el states.json, estaba probando los estados y es dificil que salga el estado EXTRACTED solo con ctrl + C porque el codigo se ejecuta en milisegundos, y el corte tiene que ser justo despues de que se extraiga el documento, pero antes que el deliver se ejecute, entonces pense implementar un raise KeyboardInterrupt o un SystemExit justo después de que se guarde el estado EXTRACTED, pero decidi no hacerlo para ahorrar tiempo y porque tambien me asegure que funcionara en el caso de que pare justo ahi.

Para motivos practicos del ejercicio decidi que la idempotency key sea el mismo que el id del documento. Me hubiera gustado hacerlo diferente, hay muchos casos en la vida real que pueden hacer que toque re-procesar el documeto y hacer que la idempotency key sea la misma que el id del documento puede generar problemas futuros. Decidi no modificarlo porque como esta ahora cumple con los parametros establecidos y pude ahorrarme tiempo para construir otras cosas prioritarias.


## Las preguntas que nos habrías hecho antes de empezar
( si esto fuera un ticket real y no una prueba. Lista las que cuyas respuestas realmente habrían cambiado tu implementación — y anota el supuesto que asumiste en su lugar.)

¿Cómo debo mostrar los resultados y dónde guardarlos?
Asumí que mostrar el resultado directamente en la terminal es suficiente dado el contexto de la prueba.

¿El worker debe procesar documentos en paralelo o secuencial?
Decidí procesarlos secuencialmente, para garantizar exactamente una entrega sin necesidad de locks ni coordinación entre procesos.

¿Dónde guardar los resultados?
Asumí que un archivo states.json local es suficiente para la escala de esta prueba.


## Una cosa con la que no estás satisfecho
( en lo que entregaste, y qué harías al respecto.)

No quede satisfecha con que cuando se agotan los reintentos por TransientError en el paso de extracción, el proceso termina con SystemExit(1) pero no guarda ningún estado. El documento queda en NEW silenciosamente, si se corre el script status no sabrá que ya falló 3 veces, lo que va en contra del requisito de inspección.

Lo corregiría agregando un estado RETRIES_EXHAUSTED que se guarde antes del SystemExit, con el mensaje del último error, para que que se pueda identificar y decidir si reintentarlo manualmente o descartarlo.

Tambien me hubiera gustado hacer mas tests que solo del batch en las pruebas unitarias.



