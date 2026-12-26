from django.core.management.base import BaseCommand
from roads.models import Survey
class Command(BaseCommand):
    help="Recover interrupted jobs. Stop ALL workers first."
    def handle(self,*args,**kwargs):
        n=Survey.objects.filter(state="processing").update(state="queued",progress=0,error="")
        self.stdout.write(f"Requeued {n} jobs.")
