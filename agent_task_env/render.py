"""Render a self-contained demo page.

The page is generated from real runs: the schedules are the ones the policies
actually produced and the scores are the ones the scorer actually gave. Nothing
is recomputed in the browser, because a second implementation of the scorer in
JavaScript would eventually disagree with the Python one and nobody would
notice. The browser only animates what Python computed.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

from . import policies, registry
from .env import TicketQueueEnv
from .models import Instance
from .scoring import score

REPO_URL = "https://github.com/jainvaibhav-stack/agent-task-env"

_STYLE = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body { margin: 0; padding: 28px 20px 60px; font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: #16181d; background: #f7f7f5; }
main { max-width: 900px; margin: 0 auto; }
h1 { font-size: 26px; margin: 0 0 6px; letter-spacing: -0.02em; }
h2 { font-size: 17px; margin: 34px 0 4px; }
p.lede { margin: 0 0 18px; color: #4a4f57; max-width: 62ch; }
p.meta { margin: 0 0 14px; color: #6b7280; font-size: 13px; }
a { color: #1d4ed8; }
.card { background: #fff; border: 1px solid #e4e4e0; border-radius: 10px; padding: 14px 16px 16px; margin: 0 0 14px; }
.head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
.pname { font-weight: 600; font-size: 15px; }
.pname.best::after { content: " best"; font-weight: 500; font-size: 11px; color: #15803d; background: #dcfce7; border-radius: 999px; padding: 1px 7px; margin-left: 6px; vertical-align: 1px; }
.score { font-variant-numeric: tabular-nums; font-weight: 600; font-size: 15px; }
.counters { color: #6b7280; font-size: 12.5px; }
.lane { display: grid; grid-template-columns: 68px 1fr; align-items: center; gap: 8px; margin: 4px 0; }
.lane-label { font-size: 12px; color: #6b7280; }
.track { position: relative; height: 26px; background: #f1f1ee; border-radius: 5px; overflow: hidden; }
.blk { position: absolute; top: 0; height: 100%; border-radius: 5px; font-size: 10.5px; color: #fff; display: flex; align-items: center; justify-content: center; overflow: hidden; white-space: nowrap; transition: opacity .18s linear; }
.blk.ok { background: #2f7d5b; }
.blk.late { background: #b4382f; }
.blk.future { opacity: .18; }
.dropped { margin-top: 10px; font-size: 12.5px; color: #6b7280; }
.chip { display: inline-block; border: 1px solid #d8d8d3; border-radius: 999px; padding: 1px 8px; margin: 0 4px 4px 0; font-size: 11.5px; color: #4a4f57; background: #faf9f7; }
.axis { display: flex; justify-content: space-between; font-size: 11px; color: #9ca3af; margin: 4px 0 0 76px; }
.bar { display: flex; align-items: center; gap: 10px; margin: 18px 0 6px; }
button { font: inherit; font-size: 13px; padding: 5px 12px; border-radius: 7px; border: 1px solid #d8d8d3; background: #fff; cursor: pointer; }
button:hover { background: #f1f1ee; }
.clock { font-variant-numeric: tabular-nums; font-size: 13px; color: #4a4f57; }
footer { margin-top: 34px; color: #6b7280; font-size: 12.5px; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; background: #efeeea; padding: 1px 5px; border-radius: 4px; }
"""

_SCRIPT = """
(function () {
  var horizon = Number(document.body.dataset.horizon || 10);
  var t = horizon, playing = false, timer = null;
  var clock = document.getElementById('clock');
  var btn = document.getElementById('play');
  function paint() {
    var blocks = document.querySelectorAll('.blk');
    for (var i = 0; i < blocks.length; i++) {
      var start = Number(blocks[i].dataset.start);
      blocks[i].classList.toggle('future', start > t);
    }
    clock.textContent = 'hour ' + t + ' of ' + horizon;
  }
  function tick() {
    t += 1;
    if (t > horizon) { t = horizon; playing = false; clearInterval(timer); btn.textContent = 'Replay the day'; }
    paint();
  }
  btn.addEventListener('click', function () {
    if (playing) {
      playing = false;
      clearInterval(timer);
      btn.textContent = 'Play the day';
      return;
    }
    t = 0;
    playing = true;
    btn.textContent = 'Pause';
    paint();
    timer = setInterval(tick, 520);
  });
  paint();
})();
"""


@dataclass
class PolicyRun:
    name: str
    env: TicketQueueEnv
    score: int
    routed: int
    late_hours: int
    unrouted: int
    inversions: int


def _runs(instance: Instance, policy_names: Sequence[str]) -> List[PolicyRun]:
    runs: List[PolicyRun] = []
    for name in policy_names:
        env = policies.run(instance, registry.get(name))
        report = score(instance, env.assignments)
        runs.append(
            PolicyRun(
                name=name,
                env=env,
                score=report.score,
                routed=len(env.assignments),
                late_hours=report.lateness_hours,
                unrouted=report.unrouted,
                inversions=report.inversions,
            )
        )
    return runs


def _block(assignment, horizon: int) -> str:
    left = assignment.start / horizon * 100
    width = (assignment.finish - assignment.start) / horizon * 100
    late = assignment.finish > assignment.deadline
    label = html.escape(assignment.ticket_id)
    title = (
        f"{assignment.ticket_id} on {assignment.queue_id}: hours "
        f"{assignment.start}-{assignment.finish}, due {assignment.deadline}"
    )
    return (
        f'<div class="blk {"late" if late else "ok"}" data-start="{assignment.start}" '
        f'style="left:{left:.3f}%;width:{width:.3f}%" title="{html.escape(title)}">{label}</div>'
    )


def _axis(horizon: int) -> str:
    middle = horizon // 2
    return (
        f'<div class="axis"><span>hour 0</span>'
        f'<span>hour {middle}</span><span>hour {horizon}</span></div>'
    )


def _card(instance: Instance, run: PolicyRun, best: int, best_count: int, horizon: int, show_best: bool) -> str:
    lanes: List[str] = []
    for queue in instance.queues:
        blocks = "".join(
            _block(a, horizon) for a in run.env.assignments if a.queue_id == queue.id
        )
        lanes.append(
            f'<div class="lane"><span class="lane-label">{html.escape(queue.id)}</span>'
            f'<div class="track">{blocks}</div></div>'
        )

    routed = {a.ticket_id for a in run.env.assignments}
    dropped = [t.id for t in instance.tickets if t.id not in routed]
    dropped_html = ""
    if dropped:
        chips = "".join(f'<span class="chip">{html.escape(t)}</span>' for t in dropped)
        dropped_html = f'<div class="dropped">Left unrouted: {chips}</div>'

    best_class = " best" if show_best and run.score == best and best_count == 1 else ""
    return (
        '<div class="card">'
        f'<div class="head"><span class="pname{best_class}">{html.escape(run.name)}</span>'
        f'<span class="score">{run.score}</span>'
        f'<span class="counters">routed {run.routed}/{len(instance.tickets)} &middot; '
        f'late hours {run.late_hours} &middot; unrouted {run.unrouted} &middot; '
        f'inversions {run.inversions}</span></div>'
        + "".join(lanes)
        + _axis(horizon)
        + dropped_html
        + "</div>"
    )


def page(instances: Sequence[Instance], policy_names: Sequence[str] | None = None) -> str:
    names = list(policy_names or registry.names())
    horizon = max(q.capacity for i in instances for q in i.queues)

    sections: List[str] = []
    for instance in instances:
        runs = _runs(instance, names)
        best = max(r.score for r in runs)
        best_count = sum(1 for r in runs if r.score == best)
        instance_horizon = max(q.capacity for q in instance.queues)
        show_best = len(runs) > 1
        cards = "".join(
            _card(instance, run, best, best_count, instance_horizon, show_best) for run in runs
        )
        sections.append(
            f"<h2>{html.escape(instance.name)}</h2>"
            f'<p class="meta">{len(instance.tickets)} tickets &middot; '
            f"{instance.total_effort}h of work &middot; {instance.total_capacity}h of capacity "
            f"&middot; load {instance.total_effort / instance.total_capacity:.2f} &middot; "
            f"{html.escape(instance.note)}</p>"
            f"{cards}"
        )

    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>agent-task-env: three policies, one day of tickets</title>\n"
        f"<style>{_STYLE}</style>\n</head>\n<body data-horizon=\"{horizon}\">\n<main>\n"
        "<h1>Three policies, one day of tickets</h1>\n"
        '<p class="lede">Each row is a queue working through its tickets back to back. '
        "Green finished inside its SLA, red did not, and a ticket with no block at all was "
        "left unrouted. The scores are computed by the Python scorer and the schedules are "
        "the ones these policies actually produced; the browser only plays the day back.</p>\n"
        '<div class="bar"><button id="play">Replay the day</button>'
        f'<span class="clock" id="clock">end of day, hour {horizon}</span></div>\n'
        + "\n".join(sections)
        + f"\n<footer>Scored as 100 minus 10 per unrouted ticket, 4 per hour past an SLA and 1 "
        f"per priority inversion, floored at zero. Source and design notes: "
        f'<a href="{REPO_URL}">{REPO_URL.replace("https://", "")}</a>. '
        f"Regenerate with <code>python -m agent_task_env demo --out demo/index.html</code>."
        "</footer>\n</main>\n"
        f"<script>{_SCRIPT}</script>\n</body>\n</html>\n"
    )


def write(path: str | Path, instances: Sequence[Instance], policy_names: Sequence[str] | None = None) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page(instances, policy_names), encoding="utf-8")
    return target
