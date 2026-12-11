# Morral Común

[Español](LEEME.md)

Morral Común is an offline AI assistant for one person, on Tails. It comes on a second USB stick: start Tails, plug the stick in and open it. Nothing gets installed and it never uses the internet. It translates into Spanish, English, Portuguese or French, rewrites a text in plain words, drafts a letter from notes, summarizes, and answers questions about a text by quoting the sentences its answer rests on.

It is the third tool of Común, after [Sala Común](https://github.com/rderoock/comun) for meetings and [Aprende Común](https://github.com/rderoock/aprende) for a group's own speech model. Its prompts are Sala's (`comun/prompts.py`, copied into `vendor/`).

## How it works

The stick carries Mozilla's [llamafile](https://github.com/mozilla-ai/llamafile), a single program that runs a model on the processor, along with one model and a small window written in Python and GTK 3, which Tails already has. Morral talks to llamafile over a Unix socket in a private folder, so it opens no network port. llamafile's server mode sandboxes itself: it can't connect out, write or delete files, or start other programs, and `--confine-reads` keeps it to its own folders. If the stick doesn't allow running programs, Morral runs llamafile from a copy in memory. Nothing is written to the stick or the computer unless the person presses Save.

"Keep Morral in my Tails" copies everything into the Persistent Storage, checks the copy against the stick's SHA256SUMS and adds Morral to the Applications menu. With Tails' Dotfiles feature turned on, the menu entry survives a restart. After that the stick can go to someone else.

## Making sticks

Sticks are meant to come from a group, the way a Sala charter does. Whoever makes them picks the model and puts the group's own words on the stick: names, places and terms the model should leave alone or always translate one way.

On any Linux computer with internet and Python 3:

```
python3 scripts/make_stick.py --folder /tmp/MORRAL --words palabras.txt     # just the files
sudo python3 scripts/make_stick.py --device /dev/sdX --words palabras.txt   # erases that stick
```

`stick/palabras.txt` shows the format of the word list, and `stick/LEEME.txt` is the guide that goes on the stick, in Spanish and English. The stick needs 8 GB, and the computer needs 8 GB of RAM.

## Models

`--model` picks one from `scripts/models.txt`, each pinned by SHA-256. The default is Ministral 3 3B, an official Apache 2.0 release from Mistral and the smallest of the four, so the fastest on an 8 GB laptop. The others are Alibaba's Qwen3 4B, an abliterated Qwen3 4B whose refusals were removed by an anonymous uploader, and Olmo 3 7B from Ai2, which needs 16 GB of RAM.

Sala's political test (`scripts/politics.py` in comun) has each model summarize seven invented meetings on subjects a government might want softened, and counts the facts that survive. No model was clearly the most faithful. The abliterated one refused less but kept no more, and every model softened or dropped something.

## Limits

Morral never uses the network, and llamafile's sandbox blocks any connection. Text stays in memory unless someone saves it, but anyone at the screen can read it, and the stick shows that Morral is there. It has not been built or tested to hold up under targeted surveillance: Tails can't protect against a compromised computer, and no one outside the project has reviewed Morral. Treat what it writes as a draft to check, never as the record of a meeting, an arrest or an abuse.

`SHA256SUMS` catches a damaged copy. It can't catch a stick someone altered on purpose, because whoever changes the files can change the list too. Signed releases would fix that; there are none yet.

## Status

Prototype. Try it with invented or public texts until it has been tested on Tails and reviewed. The tests run on Ubuntu 24.04 and Debian 13 (Tails 7 is built on Debian 13) with a stand-in engine on every change, and a manual job runs the real llamafile and model. It has not been tried on a real Tails stick. That test should answer:

1. Does llamafile start and sandbox itself on Tails, both from the stick and from a copy in memory?
2. Does double-clicking "Abrir Morral" run it, and what does Tails ask first?
3. How long does the model take to load and answer on an ordinary 8 GB laptop?

```
PYTHONPATH=.:vendor xvfb-run python3 -m pytest tests/
```

AGPL-3.0-or-later (see LICENSE). llamafile is Apache 2.0, and each model has its own license on its Hugging Face page.
