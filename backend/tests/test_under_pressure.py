"""What happens when many people arrive at once, or the model misbehaves. No real model is called."""

import threading
import time

from app.api import routes
from tests.test_api import Fake  # noqa: F401


def test_first_visitors_at_the_same_moment_all_get_an_answer(monkeypatch):
    monkeypatch.setattr(routes, "_services", {})

    def slow_start(_token):
        time.sleep(0.02)
        return Fake()

    for module, name in ((routes.caption, "Caption"), (routes.context, "Context"), (routes.enhanced_context, "Enhanced_context"),
                         (routes.sentiment, "Sentiment"), (routes.story, "Story")):
        monkeypatch.setattr(module, name, slow_start)
    found = []

    def visit(wait):
        time.sleep(wait)
        found.append(len(routes.services()))

    visitors = [threading.Thread(target=visit, args=(i * 0.01,)) for i in range(10)]
    [v.start() for v in visitors]
    [v.join() for v in visitors]
    assert found == [5] * 10
