import logging
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from .models import Survey,Observation
from .analysis import Detector,scan,position

log=logging.getLogger(__name__)
def process_next(detector=None):
    pk=Survey.objects.filter(state="queued").order_by("created").values_list("pk",flat=True).first()
    if pk is None: return False
    if Survey.objects.filter(pk=pk,state="queued").update(state="processing",progress=0,error="",updated=timezone.now())!=1:
        return True
    s=Survey.objects.get(pk=pk)
    files=[]
    try:
        detector=detector or Detector()
        def progress(p):
            Survey.objects.filter(pk=pk,state="processing").update(progress=p,updated=timezone.now())
        duration,samples=scan(s.video.path,detector,progress)
        with transaction.atomic():
            for sample in samples:
                t=sample.pop("second")
                y,x=position(s.track,t)
                data=sample.pop("jpeg")
                e=Observation(survey=s,second=t,lat=y,lng=x,**sample)
                e.evidence.save(f"{s.pk}-{t}.jpg",ContentFile(data),save=False)
                files.append(e.evidence)
                e.save()
            s.state="complete";s.progress=100;s.duration=duration;s.model_version=detector.version
            s.save(update_fields=["state","progress","duration","model_version","updated"])
    except Exception as exc:
        log.exception("Job failed: %s",pk)
        for f in files: f.delete(save=False)
        Survey.objects.filter(pk=pk).update(state="failed",error="Processing failed. Check the clip format and worker log.",updated=timezone.now())
    return True
