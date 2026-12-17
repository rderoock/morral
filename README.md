# Morral Común

[Español](LEEME.md)

Morral Común is an offline AI assistant for one person, on Tails. It comes on a second USB stick: start Tails, plug the stick in and open it. Nothing gets installed and it never uses the internet. It translates into Spanish, English, Portuguese or French, rewrites a text in plain words, drafts a letter from notes, summarizes, and answers questions about a text by quoting the sentences its answer rests on.

It is the third tool of Común, after [Sala Común](https://github.com/rderoock/comun) for meetings and [Aprende Común](https://github.com/rderoock/aprende) for a group's own speech model. A fourth, Enseña Común, is an early prototype: [Serambi](https://github.com/rderoock/serambi). Its prompts are Sala's (`comun/prompts.py`, copied into `vendor/`).

## How it works

The stick carries Mozilla's [llamafile](https://github.com/mozilla-ai/llamafile), a single program that runs a model on the processor, along with one model and a small window written in Python and GTK 3, which Tails already has. Morral talks to llamafile over a Unix socket in a private folder, so it opens no network port. llamafile's server mode sandboxes itself: it can't connect out, write or delete files, or start other programs, and `--confine-reads` keeps it to its own folders. If the stick doesn't allow running programs, Morral runs llamafile from a copy in memory. Nothing is written to the stick or the computer unless the person presses Save.

"Keep Morral in my Tails" copies everything into the Persistent Storage, checks the copy against the stick's SHA256SUMS and adds Morral to the Applications menu. With Tails' Dotfiles feature turned on, the menu entry survives a restart. After that the stick can go to someone else.

## The group's package

A group that runs Sala can let members carry some of what it keeps: its words, its approved minutes, its own speech models, and a translation add-on the group has tested and chosen. The charter's `carry` rule decides which, by vote. The facilitator makes one encrypted file in Sala; "Group package…" in Morral opens it with the passphrase Sala showed. The group's words are then used in every task, and its minutes appear under "Group documents", ready for "Ask about a text".

If the package carries a translation add-on for the same text model as this stick's, Morral restarts its engine once to load it and shows one tick box, "Group add-on". The add-on is used only for translating, when the box is ticked or when the target is the group's language. An add-on made for a different text model is ignored, and the status line says so. llamafile loads add-ons only at start, which is why the restart happens. Known problem: llamafile 0.10.7 crashes while loading an add-on in our CI check (a tiny model and a tiny add-on that llama.cpp's own server loads and applies correctly). Until that is understood, a real add-on may not load in Morral. When it does not, Morral says so and carries on without it. Not run on Tails.

If Morral is kept in the Persistent Storage, the package is kept there too. Otherwise it is gone when Morral closes. Each set of minutes is deleted on the date the group's charter set, the next time Morral starts. Anyone can copy a document before then; the group is trusting the people it gives a package to.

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

`SHA256SUMS` catches a damaged copy. A stick made with `--sign ~/.ssh/key` also carries `SHA256SUMS.sig`. The first time someone keeps Morral, it records the signing key and shows its fingerprint, to compare with the one published by whoever made the stick. After that, an update is copied only if the same key signed it. An unsigned stick can't be told apart from one someone altered on purpose.

## Status

Prototype. Try it with invented or public texts until it has been tested on Tails and reviewed. The tests run on Ubuntu 24.04 and Debian 13 (Tails 7 is built on Debian 13) with a stand-in engine on every change, and a manual job runs the real llamafile and model. It has not been tried on a real Tails stick. That test should answer:

1. Does llamafile start and sandbox itself on Tails, both from the stick and from a copy in memory?
2. Does double-clicking "Abrir Morral" run it, and what does Tails ask first?
3. How long does the model take to load and answer on an ordinary 8 GB laptop?
4. Do `gpg` and `ssh-keygen` behave on Tails as they do on Debian 13, for packages and signatures?

Dictation with the group's own speech model is planned but waits for that test. Omnilingual needs fairseq2n, which is published only for Python 3.10 to 3.12, and Tails 7 has Python 3.13. Morral would have to carry its own Python, torch and the model, about 2.5 GB, and run them from the Persistent Storage. Packages can already hold the group's speech models, so the format won't change.

```
PYTHONPATH=.:vendor xvfb-run python3 -m pytest tests/
```

AGPL-3.0-or-later (see LICENSE). llamafile is Apache 2.0, and each model has its own license on its Hugging Face page.
