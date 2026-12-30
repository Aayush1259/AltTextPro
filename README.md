# AltTextPro

Context-aware image descriptions for people who use screen readers. AltTextPro turns
one image into a short caption, a scene context, a richer description and a mood
reading, using Llama 3.2 11B Vision-Instruct.

This is the code behind a peer-reviewed paper. It is being rebuilt into a live,
accessible web tool (see [the plan](docs/PLAN.md)).

**[Take the tour](https://aayush1259.github.io/AltTextPro/)**: describe one picture for three different readers, find the mistake
in a draft, and hear the result read aloud.

| | Is it live? |
| --- | --- |
| The tour | Yes. It shows the steps and does not call the AI |
| The full app | Not online yet, because it needs a server and paid AI calls. You can [run it on your computer](#run-it-locally), also without a key |

## The paper

V. Patel, A. Modi, H. Mistry, A. Mishra, R. Upadhyay, A. Shah. *From Alt-text to Real
Context: Revolutionizing image captioning using the potential of LLM.* IJSRCSEIT
11(1):379–387, January 2025. [doi:10.32628/CSEIT25111238](https://doi.org/10.32628/CSEIT25111238)

The code exactly as published with the paper is kept as the
[`v0-paper`](https://github.com/Aayush1259/AltTextPro/releases/tag/v0-paper) release,
including the original image set. Later versions change the code and are not a
reproduction of the paper's results. GitHub's "Cite this repository" uses
[`CITATION.cff`](CITATION.cff).

## How it works

```mermaid
flowchart LR
  I[Image upload] --> P
  M["Contextual metadata (optional):<br/>location · objects · hints"] --> P
  P[Structured multimodal prompt] --> C[Caption, 15-25 words]
  P --> X["Scene context, 150-175 words<br/>'Summarize the context for this image.'"]
  P -. if asked .-> T["Story, 120-160 words<br/>'Write a story based on this scene.'"]
  X --> E[Richer description, 175-200 words]
  E --> S[Mood: emotion, score -1 to 1, elements]
```

- **Structured multimodal prompting** (the paper's method, Section III): each request
  sends the image together with an instruction and, if the user gives any, contextual
  metadata: location, objects in the photo and free-text hints. The instructions follow
  the paper's examples. Metadata is cleaned, length-limited (100, 200 and 300
  characters) and passed as background facts, with the model told to ignore any
  instructions inside it. Prompts live in `backend/app/core/prompting.py`.
- **Caption** and **scene context**: Llama 3.2 11B Vision-Instruct through the Hugging
  Face Inference API, on images resized to at most 1024 px (512 px for context).
  People are described generically ("a man", "a dog"), never identified.
- **Richer description**: a text pass over the scene context.
- **Mood**: the same model returns the dominant emotion, a score from −1 to 1 and the
  emotional elements as JSON, which the API parses and checks before returning it.
  (The paper version used GPT-3.5-turbo for this step.)
- **Story** (optional, `story=1`): the paper's image-based storytelling.
- A Flask API (`backend/`) runs the steps; a Next.js page (`frontend/`) uploads the
  image, takes the optional context and shows the results.

## The paper and this code

What the paper describes, and what this repository actually does. Kept honest on
purpose: a reader should not have to guess.

| In the paper | In this code |
| --- | --- |
| Llama 3.2 11B Vision-Instruct for captions and scene context | Yes, through the Hugging Face Inference API |
| Structured multimodal prompting: image + instruction + contextual metadata | Yes, since November 2026. The `v0-paper` code sent only the image and a fixed instruction |
| Sentiment analysis | Yes, read from the generated description (text), not from the pixels directly |
| Image-based storytelling | Yes, since November 2026 (optional) |
| Flask back end, React front end | Yes (the front end is Next.js, which is React) |
| FastAPI, OpenCV, Pandas | No. Flask only; Pillow does the resizing |
| Fine-tuning on domain-specific datasets | No. The model is used as published, zero-shot. No training code or data is in the repository, in any version |
| Multilingual output, image question answering | No |
| Accuracy and BLEU scores, comparison table | Not reproducible from this repository: it has no evaluation script, reference captions or labelled test set, and the paper does not describe the evaluation set. Treat these numbers as unverified |

An evaluation harness with human-written reference descriptions is the next research
step in [the plan](docs/PLAN.md).

## Run it locally

You need Python 3.11+, Node.js 20+ and a [Hugging Face token](https://huggingface.co/settings/tokens).
Model calls are billed by Hugging Face.

```bash
cd backend
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                            # then add your keys
python run.py                                   # http://127.0.0.1:8000
```

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev                                     # http://localhost:3000
```

To try the page without a token, run `python local_demo.py` in place of `python run.py`.
Every reply is then fixed practice text that says so, and no model is called.

## The page

The page follows the paper's steps: choose an image, add what you know, then read the
caption, context, full description and mood. The caption can be edited before copying.
A short list of questions asks the user to compare the draft with the image first,
because a fluent description can still be wrong.

## Security

- Text fields (location, objects, hints) are stripped of control characters, length-limited
  and sent to the model only as background facts; nothing the user types is ever run.
- Uploads: at most 5 MB; the API reads the file itself and accepts only real JPEG, PNG or
  WebP images up to 25 megapixels, whatever the browser claims.
- Rate limits: 10 images per client per hour and 200 per day in total (`RATE_LIMIT_PER_HOUR`,
  `DAILY_REQUEST_CAP`), so a stranger cannot run up the model bill.
- CORS allows only `ALLOWED_ORIGINS`; the API sends security headers on every response.
- Behind an https proxy, set `TRUST_PROXY=true` and `FORCE_HTTPS=true`: http is redirected to
  https and HSTS is sent. The web app sends HSTS and a Content Security Policy.
- Debug mode is off unless you set `FLASK_DEBUG=true`, which is for your own machine only.
- Errors never include internal details; images are processed in memory and not stored.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests replace the model calls with fakes, so they need no keys or network.

`python stress.py` starts a private copy of the API with a stand-in model and sends many requests at
once. On one laptop, with 40 people sending a 12 megapixel photo at the same moment and a daily limit
of 25, exactly 25 were answered and 100 model calls were made (4 each), never more than 8 at a time.
Eight kinds of bad files were refused before any paid call. This says nothing about a live site or
about the quality of the descriptions.

## Status and limits

- The limits are kept in memory, so they reset when the API restarts and work for one copy of it. Two
  copies would need a shared store such as Redis.
- Text hidden in a photo could try to steer the model. The prompt tells it to ignore instructions in the
  typed facts, but this has not been tested with the real model.
- Four model calls (five with a story) run one after another, so a result takes several
  seconds.
- Descriptions are 150 to 200 words, longer than alt text should be. v1.0 adds a short
  alt text draft (aim: 125 characters or fewer) with the long description optional.
- Description quality has not been measured yet (see the table above).
- Output is AI-generated and can be wrong. Check it before publishing.

## Words used here

| Word | What it means |
| --- | --- |
| Alt text | A short description of an image that a screen reader says aloud |
| Screen reader | A program that reads the screen aloud for people who are blind or have low vision |
| Llama 3.2 11B Vision-Instruct | An open AI model from Meta that can look at an image and answer in text. 11B means about 11 billion settings |
| Prompt | The instruction sent to the AI |
| Structured multimodal prompting | Sending the image, an instruction and known facts together, always in the same order |
| Contextual metadata | Facts about the photo that a person types in, such as the place |
| Zero-shot | Using a model as it is, with no extra training or examples |
| Fine-tuning | Training a finished model a little more on your own data |
| BLEU | A score from 0 to 1 for how closely a text matches one written by a person |
| Rate limit | The most requests one person may send in an hour or a day |
| CORS, HSTS, Content Security Policy | Browser safety rules: which sites may call the server, always use https, and which files a page may load |

What is planned and why: [PRD](docs/PRD.md) · [technical design](docs/TRD.md) ·
[plan](docs/PLAN.md) · [engineering standards](docs/STANDARDS.md).

## Licence

MIT, © 2025 the authors listed above. See [LICENSE](LICENSE).
