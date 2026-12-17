# Contributing / Cómo contribuir

See / Ver [Sala's CONTRIBUTING.md](https://github.com/rderoock/comun/blob/main/CONTRIBUTING.md). Tests / Pruebas: `PYTHONPATH=.:vendor xvfb-run python3 -m pytest tests/`.

## Technical notes

- **Engine.** The stick carries Mozilla's [llamafile](https://github.com/mozilla-ai/llamafile), one model, and a small window in Python and GTK 3, which Tails already has. Morral talks to llamafile over a Unix socket in a private folder, so it opens no network port. llamafile's server mode sandboxes itself with seccomp (no outgoing connections, no writing files, no starting programs), and `--confine-reads` keeps it to its own folders. If the stick does not allow running programs, Morral runs llamafile from a copy in memory.
- **Prompts** are Sala's (`comun/prompts.py`, copied into `vendor/`).
- **Keeping Morral** copies the stick into the Persistent Storage and checks the copy against the stick's `SHA256SUMS`. With `--sign`, the stick also carries `SHA256SUMS.sig`; the first copy records the signing key, and later updates must be signed with it.
- **Models** are listed in `scripts/models.txt`, each pinned by SHA-256.
- **Translation add-ons.** llamafile loads add-ons only at start, so Morral restarts its engine once when a package carries one for the same text model; an add-on for a different model is ignored. Known problem: llamafile 0.10.7 crashes while loading an add-on in CI (a tiny model and add-on that llama.cpp's own server loads correctly). Not yet run on Tails.
- **Dictation** waits for the Tails test. Omnilingual needs fairseq2n, published only for Python 3.10 to 3.12, and Tails 7 has Python 3.13, so Morral would have to carry its own Python, torch and model (about 2.5 GB) in the Persistent Storage. Packages can already hold speech models, so the format will not change.

## Notas técnicas

- **Motor.** La memoria lleva [llamafile](https://github.com/mozilla-ai/llamafile) de Mozilla, un modelo y una ventana pequeña en Python y GTK 3, que Tails ya tiene. Morral habla con llamafile por un socket Unix en una carpeta privada, así que no abre ningún puerto de red. El modo servidor de llamafile se aísla con seccomp (sin conexiones de salida, sin escribir archivos, sin iniciar programas), y `--confine-reads` lo limita a sus propias carpetas. Si la memoria no permite ejecutar programas, Morral corre llamafile desde una copia en memoria.
- **Las instrucciones** son las de Sala (`comun/prompts.py`, copiado en `vendor/`).
- **Guardar Morral** copia la memoria al Almacenamiento Persistente y revisa la copia con el `SHA256SUMS` de la memoria. Con `--sign`, la memoria lleva también `SHA256SUMS.sig`; la primera copia registra la llave que firmó, y las actualizaciones posteriores deben venir firmadas con ella.
- **Los modelos** están en `scripts/models.txt`, cada uno fijado por SHA-256.
- **Complementos de traducción.** llamafile solo carga complementos al iniciar, así que Morral reinicia su motor una vez cuando un paquete trae uno para el mismo modelo de texto; uno hecho para otro modelo se ignora. Problema conocido: llamafile 0.10.7 se cae al cargar un complemento en CI (un modelo y un complemento diminutos que el servidor de llama.cpp sí carga bien). Todavía no se ha corrido en Tails.
- **El dictado** espera la prueba en Tails. Omnilingual necesita fairseq2n, que solo se publica para Python 3.10 a 3.12, y Tails 7 trae Python 3.13, así que Morral tendría que llevar su propio Python, torch y modelo (unos 2.5 GB) en el Almacenamiento Persistente. Los paquetes ya pueden llevar modelos de voz, así que el formato no cambiará.
