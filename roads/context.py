from django.conf import settings
def app_config(request): return {"allow_registration":not settings.PRODUCTION}
