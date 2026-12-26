from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Route, Survey
from .summary import video_summary


class VideoReportTest(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("report-owner")
        self.other = get_user_model().objects.create_user("report-other")
        self.survey = Survey.objects.create(
            route=Route.objects.create(name="Report route"), owner=self.owner,
            recorded=timezone.now(), state="complete", duration=8, progress=100,
        )
        self.url = f"/survey/{self.survey.pk}/"
        self.client.force_login(self.owner)

    def test_aggregate_report_and_review(self):
        s = self.survey
        e = s.events.create(second=0, kind="Pothole", reason="Neural network candidate",
            detections=[{"label":"Pothole"},{"label":"Pothole"},{"label":"Crack"}],
            lat=18.7, lng=73.3)
        s.events.create(second=2, kind="Poor visibility", reason="Brightness / contrast screening",
            detections=[{"label":"Manhole"}], sign_text=[{"text":"Goa"}])
        s.events.create(second=4, kind="Manhole", reason="Neural network candidate; manhole may be normal",
            detections=[{"label":"Manhole"}], status="ignored")
        s.events.create(second=6, kind="Clear", severity=0,
            reason="No flag; manual review required", status="confirmed")
        response = self.client.get(self.url)
        self.assertContains(response, "Overall video analysis")
        self.assertContains(response, "Detailed frame evidence (4 samples)")
        self.assertContains(response, "2 of 4 sampled frames")
        self.assertContains(response, 'id="evidence-review" >')
        r = response.context["summary"]
        self.assertEqual(r["flagged"], 2)
        self.assertEqual(r["flagged_pct"], 50)
        self.assertEqual(r["gps"], 1)
        self.assertEqual(r["ocr"], 1)
        self.assertEqual(r["pending"], 2)
        self.assertEqual(r["ignored"], 1)
        self.assertEqual(r["confirmed"], 1)
        self.assertEqual(r["score"], 10)
        rows = {row["label"]: row["count"] for row in r["ai_rows"]}
        self.assertEqual(rows, {"Pothole":1, "Crack":1, "Manhole":2, "Poor visibility":1})
        # Editing the human category does not rewrite the original AI results.
        response = self.client.post(self.url, dict(event=e.pk,kind="Crack",severity=2,status="confirmed"),follow=True)
        self.assertContains(response, 'id="evidence-review" open')
        self.assertEqual(response.context["summary"]["score"], 7)
        self.assertEqual(response.context["summary"]["ai_rows"], r["ai_rows"])
        self.assertEqual(response.context["summary"]["reviewed_issues"], 1)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_incomplete_unreviewed_and_no_gps(self):
        self.survey.events.create(second=0,kind="Pothole",severity=2,
            detections=[{"label":"Pothole"}])
        result = video_summary(self.survey, list(self.survey.events.all()))
        self.assertTrue(result["incomplete"])
        self.assertIsNone(result["score"])
        self.assertEqual(result["gps"], 0)
        self.assertEqual(result["flagged"], 1)
        self.assertContains(self.client.get(self.url), "Partial sampling")
        self.assertIsNone(self.client.get("/api/routes/").json()["routes"][0]["score"])

    def test_processing_has_no_finished_report(self):
        self.survey.state = "processing"
        self.survey.save()
        response = self.client.get(self.url)
        self.assertNotContains(response, "Overall video analysis")
        self.assertContains(response, "Keep the AI worker running")
