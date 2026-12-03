import json

from engineer import lessons
from experiments import lessons as learn

KNOWN = {"memo-task": "Settlement memo for a warehouse", "route-task": "Duct routing"}


def row(task, score, run="r1", discipline="civil"):
  return {"task": task, "score": score, "run": run, "discipline": discipline}


def test_pick_prefers_own_discipline_and_caps():
  pool = [{"id": "g", "text": "x", "discipline": "any"}, {"id": "c", "text": "y", "discipline": "civil"},
          {"id": "m", "text": "z", "discipline": "mechanical"}]
  assert [x["id"] for x in lessons.pick(pool, "civil")] == ["c", "g"]
  assert len(lessons.pick([{"id": str(n), "text": "t"} for n in range(20)], "civil")) == lessons.MAX_LESSONS
  assert lessons.section([]) == ""
  assert "- y" in lessons.section(lessons.pick(pool, "civil"))


def test_load_drops_malformed_entries(tmp_path):
  path = tmp_path / "l.json"
  path.write_text(json.dumps({"lessons": [{"id": "a", "text": "t"}, {"id": "b"}, "junk"]}))
  assert [x["id"] for x in lessons.load(path)] == ["a"]
  assert lessons.load(tmp_path / "none.json") == []


def test_committed_lessons_pass_the_guard():
  assert all(not learn.guard(x["text"], KNOWN) for x in lessons.load())


def test_guard_rejects_task_names_titles_and_specific_values():
  assert learn.guard("In memo task, check units", KNOWN) == "names task memo-task"
  assert "title" in learn.guard("For the duct routing job keep clearances", KNOWN)
  assert "specific value" in learn.guard("Settlement should be 31.42 mm", KNOWN)
  assert learn.guard("Apply load factors of 1.2 and 1.6 and state units for every result", KNOWN) == ""


def test_split_is_stable_and_keeps_both_sides():
  ids = [f"task-{n}" for n in range(30)]
  held = [t for t in ids if learn.held_out(t)]
  assert 0 < len(held) < len(ids)
  assert held == [t for t in ids if learn.held_out(t)]


def test_compare_needs_gain_above_noise_and_no_discipline_drop():
  base = [row("a", 0.5), row("b", 0.5, discipline="mechanical")]
  assert learn.compare(base, [row("a", 0.6), row("b", 0.6, discipline="mechanical")])["accept"]
  assert learn.compare(base, [row("a", 0.51), row("b", 0.51, discipline="mechanical")])["why"] == "gain within noise"
  dropped = learn.compare(base, [row("a", 0.9), row("b", 0.3, discipline="mechanical")])
  assert not dropped["accept"] and "mechanical" in dropped["drops"]
  noisy = base + [row("a", 0.9, "r2"), row("b", 0.9, "r2", "mechanical")]
  assert learn.compare(noisy, [row("a", 0.8), row("b", 0.8, discipline="mechanical")])["noise"] == 0.4
  assert not learn.compare([], base)["accept"]


def test_stamp_records_evidence(tmp_path):
  path = tmp_path / "l.json"
  path.write_text(json.dumps({"lessons": [{"id": "a", "text": "t"}]}))
  learn.stamp("a", {"gain": 0.1}, path)
  assert json.loads(path.read_text())["lessons"][0]["evidence"] == {"gain": 0.1}
