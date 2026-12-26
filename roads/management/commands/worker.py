import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections, OperationalError
from roads.worker import process_next
from roads.analysis import Detector

class Command(BaseCommand):
    help="Process queued road surveys in a separate process."
    def add_arguments(self,parser):
        parser.add_argument("--once",action="store_true")
    def handle(self,*args,**opts):
        model=Detector()
        self.stdout.write(self.style.SUCCESS("RoadSense AI worker ready: "+model.version))
        while True:
            close_old_connections()
            try: worked=process_next(model)
            except OperationalError:
                if opts["once"]: raise
                time.sleep(2);continue
            if opts["once"]: break
            if not worked: time.sleep(2)
