import { TASK, RULE, facts } from "./prompt.js";

const $ = (id) => document.getElementById(id);
// Written by hand for this tour. No AI made these sentences.
const purposes = {
  guide: { hints: "For a travel guide for people who use wheelchairs", alt: "Café entrance with three steps. A ramp on the left leads up to the open door.", why: "A wheelchair user needs the steps, the ramp and which side it is on." },
  menu: { hints: "For the café’s own menu page", alt: "Front of the café, with a red striped awning and an open door.", why: "A customer wants to recognise the place. The ramp matters less here." },
  dogs: { hints: "For a story about cafés that welcome dogs", alt: "A brown dog waits outside a café with an open door.", why: "The story is about dogs, so the dog comes first." },
};

function showPrompt() {
  const told = facts({ location: $("location").value, objects: $("objects").value, hints: $("hints").value });
  $("prompt").replaceChildren(...[TASK, told && RULE, told && `Contextual metadata: ${told}`].filter(Boolean).map((text, i) => {
    const p = document.createElement("p"); p.textContent = text; if (i === 2) p.className = "told"; return p;
  }));
}

function choose(name) {
  const p = purposes[name];
  for (const b of $("purposes").children) b.setAttribute("aria-pressed", b.dataset.purpose === name);
  $("hints").value = p.hints; $("alt").value = p.alt; $("why").textContent = p.why;
  showPrompt(); count();
}

function count() {
  const n = $("alt").value.trim().length;
  $("count").textContent = n > 125 ? `${n} characters. Try to stay at 125 or fewer.` : `${n} characters. 125 or fewer is a good length.`;
  $("count").classList.toggle("long", n > 125);
}

$("purposes").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(b.dataset.purpose); });
for (const id of ["location", "objects", "hints"]) $(id).addEventListener("input", showPrompt);
$("alt").addEventListener("input", count);

$("draft").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if ("wrong" in b.dataset) {
    b.className = "found"; b.textContent = "The ramp is on the left side of the steps.";
    $("verdict").textContent = "You found it. The ramp is on the left, not on the right. The draft sounded sure, but it would have sent a wheelchair user to the wrong side.";
  } else {
    b.className = "fine";
    $("verdict").textContent = "That one is right. Look at the picture again and try another sentence.";
  }
});

const voice = window.speechSynthesis;
if (!voice) { $("hear").hidden = true; $("spoken").textContent = "This browser cannot read text aloud."; }
$("hear").addEventListener("click", () => {
  const text = $("alt").value.trim(); if (!text) return;
  voice.cancel(); voice.speak(new SpeechSynthesisUtterance(`Image. ${text}`));
  $("spoken").textContent = `Reading: “Image. ${text}”`;
});

choose("guide");
