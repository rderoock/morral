# Morral Común

[Español](LEEME.md)

Morral Común is an AI assistant for one person that never uses the internet. It runs on Tails, the private operating system that starts from a USB stick, and comes on a second stick: start Tails, plug Morral in, and open it. Nothing gets installed. It translates into Spanish, English, Portuguese or French, rewrites a text in plain words, drafts a letter from notes, summarizes, and answers questions about a text by quoting the sentences its answer rests on.

**Prototype.** It has not yet been tried on a real Tails stick. Use it with invented or public texts until it has been. See [what has been tested](#what-has-been-tested).

## Using it

1. Start Tails. To keep anything, unlock the Persistent Storage.
2. Plug in the Morral stick and open it in Files.
3. Double-click "Abrir Morral". If Tails asks, choose "Trust and Launch".
4. Wait a minute or two while the model loads, then pick a task, paste or open a text, and press Go.

"Keep Morral in my Tails" copies it into the Persistent Storage and adds it to the Applications menu, so the stick can go to someone else. Turn on Dotfiles in the Persistent Storage settings to keep the menu entry after a restart.

## The group's package

A group that uses [Sala Común](https://github.com/rderoock/comun) can let members carry some of what it keeps: its own words, its approved minutes, its speech models, and a translation add-on it has tested. The group decides which by vote. Sala makes one encrypted file, and "Group package…" in Morral opens it with the passphrase Sala showed. The group's words are then used in every task, and its minutes appear under "Group documents". Each set of minutes is deleted on the date the group set. Anyone can copy a document before then, so the group is trusting the people it gives a package to.

A translation add-on may not load yet, because of a known problem in the engine Morral uses. When it does not, Morral says so and works without it.

## What it protects and what it doesn't

- Morral never connects to anything, and the engine that runs the model is blocked from connecting, writing files or starting programs.
- What you write stays in memory unless you press Save.
- It does not protect against someone watching the screen or a computer that is already compromised, and the stick itself shows that Morral is there. It has not been built or tested to hold up under targeted surveillance, and no one outside the project has reviewed it.
- The model can be wrong, make things up, or soften what a text says. Treat what it writes as a draft to check, never as the record of a meeting, an arrest or an abuse.
- Every stick has a list of checksums that catches a damaged copy. A stick can also be signed: the first time someone keeps Morral, it shows the signer's fingerprint to compare with the one the stick's maker published, and after that it only accepts updates signed with the same key. An unsigned stick cannot be told apart from one someone altered on purpose.

## Which model

The default is Ministral 3 3B from Mistral, the smallest and fastest on a laptop with 8 GB of memory. The others are Qwen3 4B from Alibaba, a Qwen3 4B with its refusals removed by an anonymous uploader, and Olmo 3 7B from Ai2, which needs 16 GB. In Sala's test, where each model summarizes invented meetings on subjects a government might want softened, no model was clearly the most faithful, the one with refusals removed refused less but kept no more, and every model softened or dropped something.

## What has been tested

Automated tests run on every change on Debian 13 (which Tails 7 is built on) and Ubuntu 24.04, with a stand-in engine, and a manual job runs the real engine and model. Morral has not been tried on a real Tails stick. That test should answer:

1. Does the engine start and lock itself down on Tails, both from the stick and from a copy in memory?
2. Does double-clicking "Abrir Morral" run it, and what does Tails ask first?
3. How long does the model take to load and answer on an ordinary 8 GB laptop?
4. Do packages and signatures work on Tails as they do on Debian 13?

If you try it, please open an issue and say what happened. Dictation with the group's own speech model is planned after that test.

## Making sticks

Sticks are meant to come from a group, the way a Sala charter does. Whoever makes them picks the model and puts the group's own words on the stick: names, places and terms the model should leave alone or always translate one way. On any Linux computer with internet and Python 3:

```
python3 scripts/make_stick.py --folder /tmp/MORRAL --words palabras.txt          # just the files
sudo python3 scripts/make_stick.py --device /dev/sdX --words palabras.txt        # erases that stick
```

`--model` picks another model from `scripts/models.txt`, and `--sign ~/.ssh/key` signs the stick. `stick/palabras.txt` shows the format of the word list, and `stick/LEEME.txt` is the guide that goes on the stick, in Spanish and English. The stick needs 8 GB. Technical notes are in [CONTRIBUTING.md](CONTRIBUTING.md).

Morral is one of the [Común](https://rderoock.github.io/proyecto-comun/) tools, with [Sala](https://github.com/rderoock/comun), [Aprende](https://github.com/rderoock/aprende) and Enseña ([Serambi](https://github.com/rderoock/serambi), a prototype).

AGPL-3.0-or-later (see LICENSE). Uses Mozilla's llamafile (Apache 2.0); each model has its own license on its Hugging Face page.
