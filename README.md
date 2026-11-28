# AltTextPro

Context-aware image descriptions for people who use screen readers. AltTextPro turns
one image into a short caption, a scene context, a richer description and a mood
reading, using Llama 3.2 11B Vision-Instruct.

This is the code behind a peer-reviewed paper. It is being rebuilt into a live,
accessible web tool (see [the plan](docs/PLAN.md)). A live demo link will appear here
when v1.0 ships.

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
  I[Image upload] --> C[Caption, 15-25 words]
  I --> X[Scene context, 150-175 words]
  X --> E[Richer description, 175-200 words]
  E --> S[Mood: emotion, score -1 to 1, elements]
```

- **Caption** and **scene context**: Llama 3.2 11B Vision-Instruct through the Hugging
  Face Inference API, on images resized to at most 1024 px (512 px for context).
  People are described generically ("a man", "a dog"), never identified.
- **Richer description**: a text pass over the scene context.
- **Mood**: GPT-3.5-turbo returns the dominant emotion, a score from −1 to 1 and the
  emotional elements, as JSON.
- A Flask API (`backend/`) runs the steps; a Next.js page (`frontend/`) uploads the
  image and shows the results.

## Run it locally

You need Python 3.11+, Node.js 20+, a [Hugging Face token](https://huggingface.co/settings/tokens)
and an OpenAI API key. Model calls are billed by the providers.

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

The API refuses uploads over 5 MB and anything that is not JPEG, PNG or WebP. Debug
mode is off unless you set `FLASK_DEBUG=true`, which is for your own machine only.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The tests replace the model calls with fakes, so they need no keys or network.

## Status and limits

- Four model calls run one after another, so a result takes several seconds.
- Descriptions are 150 to 200 words, longer than alt text should be. v1.0 adds a short
  alt text draft (aim: 125 characters or fewer) with the long description optional.
- The paper's contextual metadata (location, page context) is not yet passed to the
  model. v1.0 adds it.
- Output is AI-generated and can be wrong. Check it before publishing.

What is planned and why: [PRD](docs/PRD.md) · [technical design](docs/TRD.md) ·
[plan](docs/PLAN.md) · [engineering standards](docs/STANDARDS.md).

## Licence

MIT, © 2025 the authors listed above. See [LICENSE](LICENSE).
