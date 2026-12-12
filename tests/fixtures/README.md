Two tiny files for checking that the real llamafile loads a translation add-on and applies it per request.

- `tiny-base.gguf`: a 2-layer Llama with random weights and a 300-piece vocabulary built from a few invented words. It says nothing meaningful.
- `tiny-addon.gguf`: a LoRA trained for 30 steps on one invented sentence, converted with llama.cpp's `convert_lora_to_gguf.py`. It is built for `tiny-base.gguf` and no other model.

No community data is in either file.
