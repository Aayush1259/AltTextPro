# AltTextPro: product requirements

Status: draft for v1.0 · Owner: Aayush Modi · Last updated: 2026-11-28

## One line

Upload an image, add a little page context, and get a short alt text and a longer
description you can edit and paste, based on the method in our peer-reviewed paper.

## Background

AltTextPro is the open-source code behind *From Alt-text to Real Context:
Revolutionizing image captioning using the potential of LLM* (V. Patel, A. Modi,
H. Mistry, A. Mishra, R. Upadhyay, A. Shah; IJSRCSEIT 11(1):379–387, January 2025;
DOI 10.32628/CSEIT25111238). The paper pairs an image with an instruction and
contextual metadata (location, object labels, user hints) and asks Llama 3.2 11B
Vision-Instruct for context-rich descriptions, a sentiment reading and a story.

Today the code is a research prototype. It runs only on localhost, chains four model
calls and returns 150 to 200 words, which is too long for alt text. It ignores the
contextual metadata the paper describes, and it is not deployed.

## Problem

Plain alt text names objects ("a dog on grass") and misses what the image means on
that page. Authors skip alt text because writing good alt text takes time. Readers
who use screen readers lose the meaning.

## Who it is for

| Persona | Need | What success looks like |
| --- | --- | --- |
| Content author (blogger, teacher, web or comms editor) | Good alt text fast, for a specific page | Gets a usable draft in under 20 seconds, edits it, copies it |
| Screen-reader user (the reader who benefits) | Descriptions that carry meaning, short first, details on request | Alt text is concise; the long description is optional and well structured |
| First-time visitor on a phone (often a recruiter) | See it work in under 60 seconds with no account | Taps a sample image, sees a result, understands what it did |
| Researcher or reviewer | Know how this relates to the paper | A "Method" page explains the pipeline and links the paper and the frozen release |

## Goals (v1.0)

1. Generate an editable alt text draft (aim: 125 characters or fewer) and an optional
   long description for one image, using page context when given.
2. Make the tool itself accessible: WCAG 2.2 AA, fully usable by keyboard and screen
   reader, at 375 px and on a laptop.
3. Run live on free or capped infrastructure with abuse and cost limits.
4. Publish an evaluation that anyone can rerun, comparing v1 with the paper pipeline.

## Non-goals (v1.0)

- No accounts, no saved history, no image storage.
- No public API, browser extension, CMS plugin or GitHub Action (revisit after v1).
- No identifying people. Descriptions refer to people generically, as the paper's
  prompts do.
- No claim that v1 reproduces the paper's results. That is the job of the frozen
  `v0-paper` release.

## User stories

- As an author, I upload or paste an image, optionally type what the page is about,
  and get alt text I can edit and copy in one click.
- As an author, I can say the image is decorative and get guidance to use empty alt
  text instead.
- As an author, I see a character count and a warning when alt text runs long.
- As a screen-reader user, I hear when results are ready, and I can move between
  "Alt text", "Long description" and "Mood" by heading.
- As a phone visitor, I tap one of four sample images and see a result without
  uploading anything.
- As a reviewer, I open "Method" and see the pipeline, the paper, and how v1 differs.

## The 60-second path (phone visitor)

1. Land on the page: the one-line pitch and four sample images are on the first screen.
2. Tap a sample. If the server is waking up, a message says so ("Waking up the model,
   about 30 seconds").
3. See the alt text, its length, and a Copy button. Long description and mood sit below.
4. A "How it works" link leads to the Method page and the paper.

## Scope v1.0

Must (P0):
- Upload (file picker, drag and drop, paste) with type and size checks; sample images.
- Optional context: page topic or surrounding text, location, image purpose.
- Output: alt text draft (editable, copy, character count), long description,
  mood reading. All labelled "AI-generated draft: check before publishing".
- Clear states: idle, uploading, waking up, generating, done, error with retry, and
  daily limit reached.
- Method page and privacy note: what is sent to the model provider, nothing stored.

Should (P1):
- "Decorative image" toggle with guidance.
- Compare view: v1 output beside the paper pipeline output, for the Method page.

Could (P2):
- Languages beyond English (the paper lists this as future work).

## Success metrics

All are measured by scripts in the repo. Nothing is claimed before it is measured.

- Quality: scores from `make eval` on a fixed, licensed image set, reported for v1
  and for the paper pipeline (alt text length, and human ratings on a 1–5 rubric for
  accuracy and usefulness by at least three raters).
- Speed: median and 95th-percentile time to result on a warm server, logged by the API.
- Accessibility: zero axe violations; a manual NVDA and VoiceOver pass recorded in
  `docs/accessibility.md`.
- Reliability: uptime from a free monitor; errors shown as clear messages, never a blank page.

## Dependencies and open questions

- Co-author agreement to relaunch the code as a public product, and a licence choice
  (the repo has no licence today). Blocking for public launch.
- Model access: confirm that Llama 3.2 11B Vision-Instruct is still served on Hugging
  Face Inference Providers and what it costs. Choose a fallback model if it is not.
- Budget: a monthly spend cap set by the owner in the provider console.
- Testing with screen-reader users, ideally through UW Tacoma's disability resources office.
