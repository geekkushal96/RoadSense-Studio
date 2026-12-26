from django.contrib import admin
from .models import Route, Survey, Observation
@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display=("name","demo")
    search_fields=("name",)
@admin.register(Survey)
class SurveyAdmin(admin.ModelAdmin):
    list_display=("id","route","owner","state","shared","recorded")
    list_filter=("state","shared")
    readonly_fields=tuple(f.name for f in Survey._meta.fields)
    def has_add_permission(self,request): return False
    def has_delete_permission(self,request,obj=None): return False
@admin.register(Observation)
class ObservationAdmin(admin.ModelAdmin):
    list_display=("survey","second","kind","status","confidence")
    list_filter=("kind","status")
    readonly_fields=tuple(f.name for f in Observation._meta.fields)
    def has_add_permission(self,request): return False
    def has_delete_permission(self,request,obj=None): return False
