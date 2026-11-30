"""Mesure les 3 spikes de persistance dans les mêmes conditions.

Usage, depuis spikes/persistence (le serveur de la base doit tourner pour postgresql et mongodb) :
    python bench/bench.py --spike sqlite
    python bench/bench.py --spike postgresql
    python bench/bench.py --spike mongodb

Affiche une ligne de tableau Markdown, à coller dans spikes/persistence/DISTANCE.md.
"""
import argparse
import os
import statistics
import sys
import tempfile
import threading
import time

WORKFLOW = {
    "trigger": {"service": "timer", "action": "every_day", "params": {"time": "09:00"}},
    "condition": None,
    "reactions": [{"service": "discord", "action": "send_message", "params": {"text": "{{ trigger.time }}"}}],
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spike", required=True, choices=["postgresql", "mongodb", "sqlite"])
    parser.add_argument("--workflows", type=int, default=2000, help="workflows insérés un par un")
    parser.add_argument("--threads", type=int, default=8, help="hooks qui écrivent en même temps")
    parser.add_argument("--events", type=int, default=500, help="événements écrits par chaque hook")
    args = parser.parse_args()

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), args.spike))
    from store import Store

    url = None
    if args.spike == "sqlite":
        url = os.path.join(tempfile.mkdtemp(), "bench.db")
    store = Store(url)
    store.reset()

    user_id = store.create_user("bench@example.com", "hash")
    start = time.perf_counter()
    for i in range(args.workflows):
        wf = WORKFLOW if i % 2 == 0 else {**WORKFLOW, "trigger": {"service": "github", "action": "new_issue", "params": {}}}
        store.create_workflow(user_id, f"wf-{i}", wf)
    inserts_per_s = args.workflows / (time.perf_counter() - start)

    timings = []
    for _ in range(200):
        t = time.perf_counter()
        found = store.workflows_triggered_by("timer")
        timings.append((time.perf_counter() - t) * 1000)
    assert len(found) == args.workflows // 2 + args.workflows % 2
    query_ms = statistics.median(timings)

    errors, lock = [], threading.Lock()
    barrier = threading.Barrier(args.threads)

    def hook(n: int) -> None:
        s = Store(store.url)
        barrier.wait()
        for i in range(args.events):
            try:
                s.record_event(f"bench:{n}", f"event-{i}")
            except Exception as exc:
                with lock:
                    errors.append(type(exc).__name__)
        s.close()

    threads = [threading.Thread(target=hook, args=(n,)) for n in range(args.threads)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    concurrent_per_s = args.threads * args.events / (time.perf_counter() - start)
    kept = store.count_events()
    store.close()

    error_text = "0" if not errors else f"{len(errors)} ({', '.join(sorted(set(errors)))})"
    print(f"| {args.spike} | {inserts_per_s:,.0f} écritures/s | {query_ms:.2f} ms | "
          f"{concurrent_per_s:,.0f} écritures/s | {error_text} | {kept}/{args.threads * args.events} |".replace(",", " "))


if __name__ == "__main__":
    main()
