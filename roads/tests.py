from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import cv2
from django.contrib.auth import get_user_model
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.core.management import call_command
from .models import Survey, Route
from .analysis import position, Detector, inspect_frame, read_signs
from .worker import process_next

class Workflow(TransactionTestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user("inspector",password="abc123!Q")
        self.other=get_user_model().objects.create_user("other",password="abc123!Q")
        self.client.force_login(self.user)
    def test_demo(self):
        call_command("demo");call_command("demo")
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual([r["score"] for r in self.client.get("/api/routes/").json()["routes"]],[9.4,7.6])
        s=Survey.objects.first()
        self.assertEqual(self.client.post(f"/remove/{s.pk}/").status_code,404)
    def test_clip_pipeline_privacy(self):
        with TemporaryDirectory() as tmp,self.settings(MEDIA_ROOT=Path(tmp)):
            with open("examples/sample.mp4","rb") as v,open("examples/gps.csv","rb") as g:
                res=self.client.post("/upload/",dict(video=v,gps=g,name="My road",consent="on",recorded=timezone.now().isoformat()))
            self.assertEqual(res.status_code,302)
            s=Survey.objects.get();self.assertEqual(s.state,"queued")
            self.assertTrue(process_next())
            s.refresh_from_db();self.assertEqual(s.state,"complete");self.assertEqual(s.events.count(),4)
            self.assertEqual(len(s.model_version),21)
            self.assertEqual(self.client.get(res.url).status_code,200)
            event=s.events.first()
            self.assertEqual(self.client.get(f"/evidence/{event.pk}/").status_code,200)
            self.assertIsNone(self.client.get("/api/routes/").json()["routes"][0]["score"])
            self.client.post(res.url,dict(event=event.pk,kind="Clear",severity=2,status="confirmed"))
            self.assertEqual(self.client.get("/api/routes/").json()["routes"][0]["score"],10)
            self.client.force_login(self.other)
            self.assertEqual(self.client.get(res.url).status_code,404)
            self.assertEqual(self.client.get(f"/clip/{s.pk}/").status_code,404)
            self.assertEqual(self.client.get(f"/evidence/{event.pk}/").status_code,404)
            self.assertEqual(self.client.get("/api/routes/").json()["routes"],[])
            self.client.force_login(self.user)
            self.client.post(f"/survey/{s.pk}/share/",dict(shared="yes"))
            self.client.force_login(self.other)
            r=self.client.get("/api/routes/").json()["routes"][0]
            self.assertEqual(r["score"],10);self.assertEqual(r["tracks"],[])
            self.assertEqual(self.client.post(res.url,dict(event=event.pk,kind="Pothole",severity=3,status="confirmed")).status_code,404)
            self.client.force_login(self.user)
            self.assertContains(self.client.get("/export/"),"confirmed")
            self.client.post(f"/remove/{s.pk}/")
            self.assertFalse(Path(s.video.path).exists());self.assertFalse(Path(event.evidence.path).exists())
    def test_login_required(self):
        self.client.logout()
        for p in ["/","/upload/","/export/","/api/routes/"]:
            self.assertEqual(self.client.get(p).status_code,302)
    def test_invalid_gps_and_rating(self):
        self.assertEqual(position([[0,1,2]],8),(None,None))
        r=Route.objects.create(name="Unknown")
        s=r.surveys.create(owner=self.user,state="complete",recorded=timezone.now(),shared=True)
        s.events.create(second=0,kind="Pothole",severity=3,status="confirmed")
        self.assertIsNone(self.client.get("/api/routes/").json()["routes"][0]["score"])
        e=s.events.first()
        self.assertEqual(self.client.post(f"/survey/{s.pk}/",dict(event=e.pk,kind="Pothole",status="confirmed",severity=8)).status_code,400)

class Inference(TestCase):
    def test_model_executes(self):
        frame=np.zeros((360,640,3),np.uint8)
        d=Detector(); sample=inspect_frame(frame,d)
        self.assertEqual(sample["kind"],"Poor visibility")
        self.assertTrue(sample["jpeg"].startswith(b"\xff\xd8"))
        for b in sample["detections"]: self.assertIn(b["label"],["Pothole","Crack","Manhole"])

class StudioAuth(TestCase):
    def test_signup_login_and_upload_screen(self):
        response=self.client.get("/login/")
        self.assertContains(response,"Welcome back.")
        self.assertContains(response,"Create account")
        self.assertContains(self.client.get("/register/"),"Get started.")
        response=self.client.post("/register/",dict(username="studio-inspector",password1="Studio+River79-long",password2="Studio+River79-long"))
        self.assertRedirects(response,"/")
        self.assertContains(self.client.get("/"),"Road intelligence")
        upload=self.client.get("/upload/")
        self.assertContains(upload,"Drop your dashcam video here")
        self.assertContains(upload,"GPS track CSV")
        self.assertContains(upload,'enctype="multipart/form-data"')
        self.assertContains(upload,'/static/upload.js?v=studio3')
        response=self.client.post("/logout/")
        self.assertRedirects(response,"/login/")
        self.assertRedirects(self.client.get("/upload/"),"/login/?next=/upload/")
        response=self.client.post("/login/",dict(username="studio-inspector",password="Studio+River79-long"))
        self.assertRedirects(response,"/")
