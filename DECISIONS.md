## DECISIONS.md — la parte escrita


## El problema de correctitud más difícil de esta prueba, y cómo lo resolviste
( Sé específico sobre el escenario de falla del que te estabas defendiendo.)

1. 

## Qué decidiste deliberadamente NO construir, y por qué.

Anadi una funcion llamada enrich la cual me devuelve el iva asumiendo que siempre es el 16% del precio total, el amount en la funcion extract service siempre es 0, decidi no modificar el valor porque explicitamente dice en la prueba que no es necesario y preferi concentrarme en lo mas relvante. Esto implica que los valores del iva siempre seran 0.0 porque los datos vienen del archivo stubs.py

Anadi los estados que se guardan en el states.json, estaba probando los estados y es dificil que salga el estado EXTRACTED solo con ctrl + C porque el codigo se ejecuta en milisegundos, y el corte tiene que ser justo despues de que se extraiga el documento, pero antes que el deliver se ejecute, entonces pense implementar un raise KeyboardInterrupt o un SystemExit justo después de que se guarde el estado EXTRACTED en la funcion worker, pero decidi no hacerlo para ahorrar tiempo y porque cambie directamente el estado en el json para testear que continue correctamente la ejecucion desde ese estado.

## Las preguntas que nos habrías hecho antes de empezar
( si esto fuera un ticket real y no una prueba. Lista las que cuyas respuestas realmente habrían cambiado tu implementación — y anota el supuesto que asumiste en su lugar.)

## Una cosa con la que no estás satisfecho
( en lo que entregaste, y qué harías al respecto.)

