---
name: nano-banana
description: Generate new images or edit/combine existing ones using Google's "Nano Banana" image models (Gemini image generation, served through the Gemini API). Use this when the user asks to create an image from a text description, edit or retouch a photo, merge/composite multiple images, restyle an image, add or fix text rendered inside an image, or explicitly mentions "nano banana" / "nano banana pro".
---

# Nano Banana (Gemini image generation)

"Nano Banana" is the nickname for Google's Gemini native image-generation models,
accessed through the standard Gemini API `generateContent` endpoint. There is no
separate "Nano Banana API" — it's the same Gemini API, just pointed at an image
model.

## Setup

Requires a Gemini API key (from https://aistudio.google.com/apikey) in the
environment as `GEMINI_API_KEY` (or `GOOGLE_API_KEY`). If neither is set, ask
the user for a key before doing anything else — don't invent one.

## Which model to use

Pick by picking the model string passed to `--model` / `model=`:

| Nickname | Model string (verify against the live model list before relying on it) | When to use |
|---|---|---|
| Nano Banana Pro | `gemini-3-pro-image-preview` | Best quality: complex prompts, accurate/legible text rendered in-image, compositing many (up to ~14) reference images, precise control (aspect ratio, up to 4K), consistent characters/products across a set. Slower and pricier. |
| Nano Banana 2 | `gemini-3.1-flash-image` | Good default for everyday generation/editing at speed, successor to the original Nano Banana. |
| Nano Banana (legacy) | `gemini-2.5-flash-image` | Original model; still broadly available, fine for simple one-off requests. |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | Cheapest/fastest, use for high-volume or low-stakes generations. |

Model names shift as Google ships new versions — if a call fails with a
"model not found" error, fetch `https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY`
to list currently available models before guessing further.

Default to `gemini-3-pro-image-preview` when quality/text-rendering matters,
otherwise `gemini-2.5-flash-image` for a fast, safe default.

## How to generate or edit an image

Use the helper script — it only depends on the Python standard library:

```bash
# Text-to-image
python3 .claude/skills/nano-banana/scripts/generate_image.py \
  --prompt "A watercolor painting of a fox reading a book in a library" \
  --output fox.png

# Edit an existing image (pass one or more --input images)
python3 .claude/skills/nano-banana/scripts/generate_image.py \
  --prompt "Give this room a warm, golden-hour lighting look" \
  --input room.jpg \
  --output room_edited.png

# Composite multiple images together
python3 .claude/skills/nano-banana/scripts/generate_image.py \
  --prompt "Put the person from the first image into the scene from the second image, matching the lighting" \
  --input person.png --input scene.png \
  --output composite.png

# Nano Banana Pro, specific aspect ratio and resolution
python3 .claude/skills/nano-banana/scripts/generate_image.py \
  --model gemini-3-pro-image-preview \
  --prompt "A minimalist conference poster titled 'DEEP WORK SUMMIT 2026' with clean sans-serif typography" \
  --aspect-ratio 3:4 --resolution 2K \
  --output poster.png
```

The script prints the path(s) of any saved image(s) and any accompanying text
the model returned. Run `python3 .claude/skills/nano-banana/scripts/generate_image.py --help`
for the full flag list (`--api-key`, `--model`, `--aspect-ratio`, `--resolution`,
`--n` for multiple candidates, `--output`).

## Prompting tips

- Describe the *scene*, not a keyword list: full sentences describing subject,
  setting, lighting, composition, and mood produce noticeably better results
  than comma-separated tags.
- To edit, describe the change, not the whole image: "make the sky a stormy
  sunset" works better than re-describing the entire photo.
- For multi-image composition, tell the model explicitly what to take from
  each input ("use the outfit from image 1 on the person in image 2").
- Iterate: treat the first result as a draft and follow up with edit
  instructions rather than trying to nail everything in one prompt.
- Ask for text inside an image sparingly with the legacy/flash models — use
  Nano Banana Pro when in-image text must be legible and accurate.

## Limitations to keep in mind

- All generated images carry an invisible SynthID watermark — this is
  expected and not something to work around.
- Requests that ask for real, identifiable people, or that otherwise violate
  Google's usage policies, will be refused or return a safety block in the
  response — don't try to route around a safety refusal.
- Image generation costs real money per call; don't loop/retry silently on
  ambiguous failures — surface the error to the user.
