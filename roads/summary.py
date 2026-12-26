"""Summarize a completed video's sampled observations without counting objects twice."""
from collections import Counter
from math import ceil

AI_LABELS = ("Pothole", "Crack", "Manhole", "Poor visibility")


def video_summary(survey, events):
    """Use persisted inference results so reports also work for older uploads.

    Counts represent sampled frames, not unique road defects or distance.
    Human review is independent of machine screening.
    """
    total = len(events)
    ai_counts = Counter()
    reviewed_counts = Counter()
    states = Counter()
    flagged = gps = ocr = confirmed_gps = severity_total = 0
    for event in events:
        labels = {d.get("label") for d in event.detections if isinstance(d, dict)}
        labels = labels.intersection(AI_LABELS[:3])
        if event.reason == "Brightness / contrast screening":
            labels.add("Poor visibility")
        if labels.intersection(("Pothole", "Crack", "Poor visibility")):
            flagged += 1
        ai_counts.update(labels)
        if event.sign_text:
            ocr += 1
        located = event.lat is not None and event.lng is not None
        gps += located
        states[event.status] += 1
        if event.status == "confirmed":
            severity_total += event.severity
            confirmed_gps += located
            if event.kind != "Clear":
                reviewed_counts[event.kind] += 1

    def pct(count):
        return round(100 * count / total, 1) if total else 0

    def row(label, count):
        return {"label": label, "count": count, "percent": pct(count)}

    confirmed = states["confirmed"]
    expected = ceil(survey.duration / 2) if survey.duration > 0 and not survey.route.demo else None
    ai_rows = [row(label, ai_counts[label]) for label in AI_LABELS]
    return {
        "total": total,
        "duration_label": (
            f"{int(survey.duration) // 60}m {int(survey.duration) % 60:02d}s"
            if survey.duration >= 60 else f"{survey.duration:.1f}s"
        ) if survey.duration > 0 else None,
        "expected": expected,
        "incomplete": expected is not None and total < expected,
        "flagged": flagged,
        "flagged_pct": pct(flagged),
        "unflagged": total - flagged,
        "ai_rows": ai_rows,
        "ocr": ocr,
        "gps": gps,
        "gps_pct": pct(gps),
        "confirmed_gps": confirmed_gps,
        "confirmed": confirmed,
        "ignored": states["ignored"],
        "pending": states["pending"],
        "confirmed_pct": pct(confirmed),
        "reviewed_rows": [row(label, count) for label, count in reviewed_counts.most_common()],
        "reviewed_issues": sum(reviewed_counts.values()),
        "reviewed_clear": confirmed - sum(reviewed_counts.values()),
        "score": round(10 - 3 * severity_total / confirmed, 1) if confirmed else None,
    }
