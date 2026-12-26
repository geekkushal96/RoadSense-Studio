from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

KINDS = ["Pothole","Crack","Manhole","Uneven surface","Poor visibility","Faded markings",
         "Unreadable sign","Obstructed sign","Damaged barrier","Waterlogging",
         "Roadworks","Congestion","Clear"]
TEMP = {"Poor visibility","Waterlogging","Congestion","Roadworks"}

class Route(models.Model):
    name = models.CharField(max_length=120,unique=True)
    demo = models.BooleanField(default=False)
    def __str__(self): return self.name

class Survey(models.Model):
    route = models.ForeignKey(Route,on_delete=models.PROTECT,related_name="surveys")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,null=True,blank=True)
    recorded = models.DateTimeField()
    video = models.FileField(upload_to="clips",blank=True)
    track = models.JSONField(default=list)
    shared = models.BooleanField(default=False)
    state = models.CharField(max_length=12,default="queued",choices=[(x,x) for x in ("queued","processing","complete","failed")],db_index=True)
    progress = models.PositiveSmallIntegerField(default=0)
    updated = models.DateTimeField(auto_now=True)
    error = models.CharField(max_length=250,blank=True)
    model_version = models.CharField(max_length=100,blank=True)
    duration = models.FloatField(default=0)
    created = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.route} #{self.pk}"

class Observation(models.Model):
    survey = models.ForeignKey(Survey,on_delete=models.CASCADE,related_name="events")
    second = models.FloatField()
    lat = models.FloatField(null=True)
    lng = models.FloatField(null=True)
    kind = models.CharField(max_length=50,choices=[(k,k) for k in KINDS])
    severity = models.PositiveSmallIntegerField(default=1,validators=[MinValueValidator(0),MaxValueValidator(3)])
    status = models.CharField(max_length=10,default="pending")
    reason = models.CharField(max_length=150,blank=True)
    detections = models.JSONField(default=list)
    confidence = models.FloatField(null=True)
    sign_text = models.JSONField(default=list)
    evidence = models.FileField(upload_to="evidence",blank=True)
    reviewed_at = models.DateTimeField(null=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["survey","second"],name="unique_survey_sample")]
