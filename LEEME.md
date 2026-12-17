# Morral Común

[English](README.md)

Morral Común es un asistente de inteligencia artificial para una persona que nunca usa internet. Corre en Tails, el sistema operativo privado que arranca desde una memoria USB, y viene en una segunda memoria: se inicia Tails, se conecta Morral y se abre. No se instala nada. Traduce al español, inglés, portugués o francés, reescribe un texto en palabras sencillas, redacta una carta a partir de notas, resume, y responde preguntas sobre un texto citando las frases en que se basa.

**Prototipo.** Todavía no se ha probado en una memoria de Tails real. Úsenlo con textos inventados o públicos hasta que se pruebe. Vean [qué se ha probado](#qué-se-ha-probado).

## Cómo usarlo

1. Inicien Tails. Para guardar algo, desbloqueen el Almacenamiento Persistente.
2. Conecten la memoria de Morral y ábranla en Archivos.
3. Hagan doble clic en «Abrir Morral». Si Tails pregunta, elijan «Confiar y ejecutar».
4. Esperen uno o dos minutos mientras carga el modelo; luego elijan qué hacer, peguen o abran un texto y pulsen «Hacer».

«Guardar Morral en mi Tails» lo copia al Almacenamiento Persistente y lo agrega al menú de Aplicaciones, así la memoria puede pasar a otra persona. Activen «Dotfiles» en la configuración del Almacenamiento Persistente para que siga en el menú después de reiniciar.

## El paquete del grupo

Un grupo que usa [Sala Común](https://github.com/rderoock/comun) puede dejar que sus miembros lleven parte de lo que guarda: sus palabras, sus actas aprobadas, sus modelos de voz y un complemento de traducción que ya probó. El grupo decide qué, votando. Sala hace un solo archivo cifrado, y «Paquete del grupo…» en Morral lo abre con la clave que mostró Sala. Desde entonces las palabras del grupo se usan en cada tarea, y sus actas aparecen en «Documentos del grupo». Cada acta se borra en la fecha que fijó el grupo. Antes de esa fecha cualquiera puede copiar un documento, así que el grupo confía en las personas a quienes da un paquete.

Puede que un complemento de traducción todavía no cargue, por un problema conocido del motor que usa Morral. Cuando no carga, Morral lo dice y sigue sin él.

## Qué protege y qué no

- Morral nunca se conecta a nada, y el motor que corre el modelo tiene bloqueado conectarse, escribir archivos o iniciar programas.
- Lo que escriban se queda en memoria a menos que pulsen «Guardar».
- No protege de alguien que mire la pantalla ni de una computadora ya intervenida, y la memoria misma muestra que Morral está ahí. No se construyó ni se probó para resistir vigilancia dirigida, y nadie fuera del proyecto lo ha revisado.
- El modelo puede equivocarse, inventar o suavizar lo que dice un texto. Traten lo que escribe como un borrador que hay que revisar, nunca como el registro de una reunión, una detención o un abuso.
- Cada memoria trae una lista de sumas de verificación que detecta una copia dañada. Una memoria también puede venir firmada: la primera vez que alguien guarda Morral, muestra la huella de quien firmó para compararla con la que publicó quien hizo la memoria, y después solo acepta actualizaciones firmadas con la misma llave. Una memoria sin firma no se puede distinguir de una que alguien alteró a propósito.

## Qué modelo

El predeterminado es Ministral 3 3B de Mistral, el más pequeño y rápido en una laptop con 8 GB de memoria. Los otros son Qwen3 4B de Alibaba, un Qwen3 4B al que alguien anónimo le quitó las negativas, y Olmo 3 7B de Ai2, que necesita 16 GB. En la prueba de Sala, donde cada modelo resume reuniones inventadas sobre temas que un gobierno querría suavizar, ningún modelo fue claramente el más fiel, el que no tiene negativas se negó menos pero no conservó más, y todos suavizaron u omitieron algo.

## Qué se ha probado

Las pruebas automáticas corren en cada cambio en Debian 13 (base de Tails 7) y Ubuntu 24.04, con un motor simulado, y un trabajo manual corre el motor y el modelo reales. Morral no se ha probado en una memoria de Tails real. Esa prueba debe responder:

1. ¿El motor arranca y se aísla en Tails, tanto desde la memoria como desde una copia en memoria?
2. ¿Hacer doble clic en «Abrir Morral» lo abre, y qué pregunta Tails antes?
3. ¿Cuánto tarda el modelo en cargar y en responder en una laptop común de 8 GB?
4. ¿Los paquetes y las firmas funcionan en Tails igual que en Debian 13?

Si lo prueban, abran un issue y cuenten qué pasó. El dictado con el modelo de voz propio del grupo está planeado para después de esa prueba.

## Hacer memorias

Las memorias deben venir de un grupo, igual que una carta de Sala. Quien las hace elige el modelo y pone en la memoria las palabras propias del grupo: nombres, lugares y términos que el modelo no debe tocar o que siempre debe traducir de una forma. En cualquier computadora con Linux, internet y Python 3:

```
python3 scripts/make_stick.py --folder /tmp/MORRAL --words palabras.txt          # solo los archivos
sudo python3 scripts/make_stick.py --device /dev/sdX --words palabras.txt        # borra esa memoria
```

`--model` elige otro modelo de `scripts/models.txt`, y `--sign ~/.ssh/llave` firma la memoria. `stick/palabras.txt` muestra el formato de la lista de palabras, y `stick/LEEME.txt` es la guía que va en la memoria, en español e inglés. La memoria necesita 8 GB. Las notas técnicas están en [CONTRIBUTING.md](CONTRIBUTING.md).

Morral es una de las herramientas de [Común](https://rderoock.github.io/proyecto-comun/), con [Sala](https://github.com/rderoock/comun), [Aprende](https://github.com/rderoock/aprende) y Enseña ([Serambi](https://github.com/rderoock/serambi), un prototipo).

AGPL-3.0-or-later (ver LICENSE). Usa llamafile de Mozilla (Apache 2.0); cada modelo tiene su propia licencia en su página de Hugging Face.
