from django.core.management.base import BaseCommand
from django.utils import timezone
from roads.models import Route

class Command(BaseCommand):
    help = "Load fictional checkpoint examples"
    def handle(self,*args,**kwargs):
        for name,coords,issues in [
            ("Via Kolhapur",[(18.78,73.34),(18.52,73.86),(17.68,74),(16.7,74.24),(15.49,73.83)],["Clear","Crack","Clear","Clear","Clear"]),
            ("Via Raigad",[(18.78,73.34),(18.08,73.42),(17.53,73.51),(16.99,73.32),(15.49,73.83)],["Clear","Pothole","Obstructed sign","Faded markings","Clear"])]:
            r,created = Route.objects.get_or_create(name="Khopoli → Panaji · "+name,demo=True)
            if created:
                s = r.surveys.create(recorded=timezone.now(),state="complete",progress=100,track=[[i,y,x] for i,(y,x) in enumerate(coords)])
                for i,k in enumerate(issues):
                    s.events.create(second=i,lat=coords[i][0],lng=coords[i][1],kind=k,
                        severity=0 if k=="Clear" else 2 if k=="Pothole" else 1,status="confirmed",reason="Fictional checkpoint")
