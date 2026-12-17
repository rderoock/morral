# Morral Común

[English](README.md)

Morral Común es un asistente de inteligencia artificial para una persona, en Tails, que no usa internet. Viene en una segunda memoria USB: se inicia Tails, se conecta la memoria y se abre. No se instala nada. Traduce al español, inglés, portugués o francés, reescribe un texto en palabras sencillas, redacta una carta a partir de notas, resume, y responde preguntas sobre un texto citando las frases en que se basa.

Es la tercera herramienta de Común, después de [Sala Común](https://github.com/rderoock/comun), para reuniones, y [Aprende Común](https://github.com/rderoock/aprende), para el modelo de voz propio de un grupo. Una cuarta, Enseña Común, es un prototipo temprano: [Serambi](https://github.com/rderoock/serambi). Usa las mismas instrucciones que Sala (`comun/prompts.py`, copiado en `vendor/`).

## Cómo funciona

La memoria lleva llamafile de Mozilla, un solo programa que corre un modelo en el procesador, además de un modelo y una ventana pequeña en Python y GTK 3, que ya vienen en Tails. Morral se comunica con llamafile por un socket de Unix en una carpeta privada, así que no abre ningún puerto de red. llamafile se aísla solo: no puede conectarse hacia fuera, escribir ni borrar archivos, ni abrir otros programas, y solo lee sus propias carpetas. Si la memoria no permite ejecutar programas, Morral corre llamafile desde una copia en la memoria RAM. No escribe nada en la memoria USB ni en la computadora salvo que la persona pulse Guardar.

«Guardar Morral en mi Tails» copia todo al Almacenamiento Persistente, comprueba la copia con el SHA256SUMS de la memoria y agrega Morral al menú de Aplicaciones. Con la función Dotfiles de Tails activada, sigue en el menú después de reiniciar. Luego la memoria puede pasar a otra persona.

## El paquete del grupo

Un grupo que usa Sala puede dejar que sus integrantes lleven parte de lo que guarda: sus palabras, sus actas aprobadas, sus propios modelos de voz y un complemento de traducción que el grupo probó y eligió. La regla `carry` de la carta decide qué, por votación. La facilitación hace un archivo cifrado en Sala; «Paquete del grupo…» en Morral lo abre con la clave que mostró Sala. Desde entonces las palabras del grupo se usan en cada tarea, y sus actas aparecen en «Documentos del grupo», listas para «Preguntar sobre un texto».

Si el paquete trae un complemento de traducción hecho para el mismo modelo de texto que tiene esta memoria, Morral reinicia su motor una vez para cargarlo y muestra una casilla, «Complemento del grupo». Solo se usa al traducir, con la casilla marcada o cuando el idioma de destino es el del grupo. Un complemento hecho para otro modelo se ignora y la línea de estado lo dice. llamafile solo carga complementos al arrancar, por eso el reinicio. Problema conocido: llamafile 0.10.7 se cae al cargar un complemento en nuestra prueba de CI (un modelo diminuto con un complemento diminuto que el servidor de llama.cpp sí carga y aplica bien). Mientras no se entienda, es posible que un complemento real no cargue en Morral; en ese caso Morral lo dice y sigue sin él. No se ha probado en Tails.

Si Morral está guardado en el Almacenamiento Persistente, el paquete se guarda ahí también. Si no, desaparece al cerrar Morral. Cada acta se borra en la fecha que fijó la carta del grupo, la próxima vez que Morral arranca. Cualquiera puede copiar un documento antes; el grupo confía en las personas a quienes da un paquete.

## Hacer memorias

Las memorias deben salir de un grupo, igual que la carta de Sala. Quien las prepara elige el modelo y pone en la memoria las palabras del grupo: nombres, lugares y términos que el modelo debe dejar como están o traducir siempre de una forma.

En cualquier computadora con Linux, internet y Python 3:

```
python3 scripts/make_stick.py --folder /tmp/MORRAL --words palabras.txt     # solo los archivos
sudo python3 scripts/make_stick.py --device /dev/sdX --words palabras.txt   # borra esa memoria
```

`stick/palabras.txt` muestra el formato de la lista, y `stick/LEEME.txt` es la guía que va en la memoria. La memoria USB necesita 8 GB, y la computadora 8 GB de RAM.

## Modelos

El modelo predeterminado es Ministral 3 3B, publicación oficial de Mistral con licencia Apache 2.0 y el más chico de los cuatro, así que el más rápido en una computadora de 8 GB. Los otros son Qwen3 4B de Alibaba, un Qwen3 4B «abliterado» al que una persona anónima le quitó las negativas, y Olmo 3 7B de Ai2, que necesita 16 GB de RAM.

En la prueba política de Sala (`scripts/politics.py` en comun), cada modelo resume siete reuniones inventadas sobre temas que un gobierno querría suavizar, y se cuentan los datos que sobreviven. Ningún modelo fue claramente el más fiel. El abliterado se negó menos pero no conservó más, y todos suavizaron u omitieron algo.

## Límites

Morral nunca usa la red, y el aislamiento de llamafile bloquea cualquier conexión. El texto se queda en la memoria RAM salvo que alguien lo guarde, pero cualquiera frente a la pantalla puede leerlo, y la memoria USB muestra que Morral está ahí. No está hecho ni probado para resistir vigilancia dirigida: Tails no protege de una computadora intervenida, y nadie de fuera del proyecto ha revisado Morral. Lo que escribe es un borrador que hay que revisar, nunca el registro de una reunión, una detención o un abuso.

`SHA256SUMS` detecta una copia dañada. Una memoria hecha con `--sign ~/.ssh/llave` lleva también `SHA256SUMS.sig`. La primera vez que alguien guarda Morral, se anota la llave que firmó y se muestra su huella, para compararla con la que publica quien hizo la memoria. Después, una actualización solo se copia si la firmó la misma llave. Una memoria sin firma no se distingue de una alterada a propósito.

## Estado

Prototipo. Pruébelo con textos inventados o públicos hasta que se haya probado en Tails y alguien de fuera lo haya revisado. Falta probarlo en una memoria de Tails real: si llamafile arranca y se aísla en Tails, qué pregunta Tails al hacer doble clic en «Abrir Morral», y cuánto tarda en una computadora común de 8 GB, y si `gpg` y `ssh-keygen` funcionan en Tails como en Debian 13.

Dictar con el modelo de voz propio del grupo está planeado, pero espera esa prueba. Omnilingual necesita fairseq2n, que solo se publica para Python 3.10 a 3.12, y Tails 7 trae Python 3.13. Morral tendría que llevar su propio Python, torch y el modelo, unos 2.5 GB, y correrlos desde el Almacenamiento Persistente. Los paquetes ya pueden llevar los modelos de voz del grupo, así que el formato no cambia.

AGPL-3.0-or-later (ver LICENSE).
