#!/usr/bin/env python3
"""Generate or edit images with Google's Nano Banana (Gemini image) models.

Talks directly to the Gemini API's generateContent endpoint over HTTPS using
only the Python standard library, so no extra pip packages are required.

Requires GEMINI_API_KEY (or GOOGLE_API_KEY) in the environment, or --api-key.
"""

import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

DEFAULT_MODEL = "gemini-2.5-flash-image"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", required=True, help="Text prompt describing the image to generate or the edit to apply")
    parser.add_argument("--input", action="append", default=[], dest="inputs", metavar="IMAGE_PATH",
                         help="Path to an input image (repeatable) for editing or multi-image composition")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini image model name (default: {DEFAULT_MODEL})")
    parser.add_argument("--aspect-ratio", dest="aspect_ratio", default=None,
                         help='Aspect ratio, e.g. "1:1", "16:9", "3:4" (model-dependent support)')
    parser.add_argument("--resolution", default=None, choices=["1K", "2K", "4K"],
                         help="Output resolution (supported by Nano Banana Pro / gemini-3-pro-image models)")
    parser.add_argument("--n", type=int, default=1, help="Number of candidate images to request (default: 1)")
    parser.add_argument("--output", default="output.png", help="Output path (or path prefix if --n > 1)")
    parser.add_argument("--api-key", default=None, help="Gemini API key (defaults to GEMINI_API_KEY / GOOGLE_API_KEY env var)")
    return parser.parse_args()


def load_image_part(path):
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type is None:
        mime_type = "image/png"
    with open(path, "rb") as f:
        data = f.read()
    return {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(data).decode("ascii")}}


def build_request(args):
    parts = [{"text": args.prompt}]
    for path in args.inputs:
        parts.append(load_image_part(path))

    generation_config = {
        "responseModalities": ["TEXT", "IMAGE"],
        "candidateCount": args.n,
    }
    image_config = {}
    if args.aspect_ratio:
        image_config["aspectRatio"] = args.aspect_ratio
    if args.resolution:
        image_config["imageSize"] = args.resolution
    if image_config:
        generation_config["imageConfig"] = image_config

    return {
        "contents": [{"parts": parts}],
        "generationConfig": generation_config,
    }


def call_gemini(model, api_key, body):
    url = f"{API_BASE}/{model}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Gemini API error {e.code}: {detail}")


def output_path_for(base_path, index, total):
    if total == 1:
        return base_path
    root, ext = os.path.splitext(base_path)
    return f"{root}_{index + 1}{ext or '.png'}"


def main():
    args = parse_args()
    api_key = args.api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise SystemExit("No API key found. Pass --api-key or set GEMINI_API_KEY / GOOGLE_API_KEY.")

    for path in args.inputs:
        if not os.path.isfile(path):
            raise SystemExit(f"Input image not found: {path}")

    body = build_request(args)
    response = call_gemini(args.model, api_key, body)

    candidates = response.get("candidates", [])
    if not candidates:
        feedback = response.get("promptFeedback")
        raise SystemExit(f"No candidates returned (promptFeedback={feedback})")

    saved = []
    for cand_idx, candidate in enumerate(candidates):
        finish_reason = candidate.get("finishReason")
        content = candidate.get("content", {})
        image_count_in_candidate = 0
        for part in content.get("parts", []):
            if "text" in part:
                print(part["text"])
            inline_data = part.get("inlineData") or part.get("inline_data")
            if inline_data:
                data = base64.b64decode(inline_data["data"])
                path = output_path_for(args.output, cand_idx, len(candidates))
                if image_count_in_candidate > 0:
                    root, ext = os.path.splitext(path)
                    path = f"{root}_alt{image_count_in_candidate}{ext or '.png'}"
                with open(path, "wb") as f:
                    f.write(data)
                saved.append(path)
                image_count_in_candidate += 1
        if not image_count_in_candidate and finish_reason and finish_reason != "STOP":
            print(f"Candidate {cand_idx}: no image returned (finishReason={finish_reason})", file=sys.stderr)

    if not saved:
        raise SystemExit("Model returned no image data. Check the printed text/finishReason above.")

    for path in saved:
        print(f"Saved: {path}")


if __name__ == "__main__":
    main()
