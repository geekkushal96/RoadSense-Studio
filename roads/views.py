import csv, logging, math
from collections import Counter
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render,redirect,get_object_or_404
from django.http import FileResponse,HttpResponse,JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django import forms
from .models import Route,Survey,Observation,KINDS,TEMP
from .analysis import parse_track
from .summary import video_summary

class Upload(forms.Form):
    route = forms.ModelChoiceField(queryset=Route.objects.filter(demo=False),required=False,empty_label="Create a new route")
    name = forms.CharField(max_length=120,required=False,label="New route name")
    recorded = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type":"datetime-local"}),label="Recorded at (India time)")
    video = forms.FileField(widget=forms.FileInput(attrs={"accept":".mp4,.avi,.mov"}))
    gps = forms.FileField(required=False,label="GPS CSV (optional)")
    consent = forms.BooleanField(label="I have permission to upload this clip and removed personal identifiers and audio.")
    shared = forms.BooleanField(required=False,label="Share reviewed, rounded GPS observations with signed-in users. Original video and track remain private.")
    def clean(self):
        data=super().clean()
        if bool(data.get("name"))==bool(data.get("route")):
            raise forms.ValidationError("Choose an existing route or enter a new name.")
        if data.get("name") and Route.objects.filter(name=data["name"],demo=True).exists():
            raise forms.ValidationError("That name belongs to a fictional demo.")
        if data.get("recorded") and data["recorded"]>timezone.now():
            raise forms.ValidationError("Choose a recording time in the past.")
        video=data.get("video")
        if video and (video.size>150*1024**2 or not video.name.lower().endswith((".mp4",".avi",".mov"))):
            raise forms.ValidationError("Use MP4, AVI or MOV up to 150 MB.")
        return data

def register(request):
    if request.user.is_authenticated: return redirect("home")
    if settings.PRODUCTION: return HttpResponse("Contact your workspace administrator for an account.",status=403)
    form=UserCreationForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.save();login(request,user);return redirect("home")
    return render(request,"registration/register.html",{"form":form})

def visible_routes(user):
    return Route.objects.filter(Q(demo=True)|Q(surveys__owner=user)|Q(surveys__shared=True,surveys__state="complete")).distinct().order_by("demo","id")

def report(route,user):
    surveys=route.surveys.filter(state="complete").filter(Q(owner=user)|Q(shared=True)|Q(route__demo=True)).order_by("-recorded","-pk").prefetch_related("events")
    points,seen=[],set()
    now=timezone.now()
    own_tracks=[]
    last=None
    unlocated=0
    for s in surveys:
        own=s.owner_id==user.pk or route.demo
        if own and s.track: own_tracks.append(s.track[::max(1,math.ceil(len(s.track)/500))])
        for e in s.events.order_by("second"):
            if e.status!="confirmed": continue
            if now-s.recorded>timedelta(hours=2 if e.kind in TEMP else 720) and not route.demo: continue
            if e.lat is None or e.lng is None:
                if own: unlocated+=1
                continue
            key=(round(e.lat,4),round(e.lng,4))
            if key in seen: continue
            seen.add(key)
            last=max(last,s.recorded) if last else s.recorded
            points.append(dict(lat=key[0],lng=key[1],kind=e.kind,severity=e.severity,second=e.second))
    scores=[p["severity"] for p in points]
    score=round(10-3*sum(scores)/len(scores),1) if scores else None
    breakdown=Counter(p["kind"] for p in points if p["severity"])
    return dict(id=route.pk,name=route.name,demo=route.demo,score=score,count=len(points),unlocated=unlocated,
        points=points,tracks=own_tracks,issues=sum(breakdown.values()),breakdown=dict(breakdown),
        last=last.isoformat() if last else None)

def context(request):
    routes=[report(r,request.user) for r in visible_routes(request.user)]
    surveys=Survey.objects.filter(Q(owner=request.user)|Q(route__demo=True)).select_related("route").order_by("-id")
    return dict(routes=routes,surveys=surveys[:100],
        pending=Observation.objects.filter(survey__owner=request.user,status="pending").count(),
        active=surveys.filter(state__in=["queued","processing"]).count(),
        samples=sum(r["count"] for r in routes if not r["demo"]))

@login_required
def home(request): return render(request,"home.html",context(request))
@login_required
def api(request): return JsonResponse({"routes":[report(r,request.user) for r in visible_routes(request.user)]})
@login_required
def upload(request):
    form=Upload(request.POST or None,request.FILES or None,initial={"recorded":timezone.localtime().strftime("%Y-%m-%dT%H:%M")})
    if request.method=="POST" and form.is_valid():
        d=form.cleaned_data
        if Survey.objects.filter(owner=request.user,state__in=["queued","processing"]).count()>=3:
            form.add_error(None,"Up to three active jobs per account. Wait for processing.")
        else:
            s=Survey(recorded=d["recorded"],owner=request.user,shared=d["shared"])
            try:
                s.track=parse_track(d["gps"])
                s.video.save(d["video"].name,d["video"],save=False)
                with transaction.atomic():
                    s.route=d["route"] or Route.objects.get_or_create(name=d["name"])[0]
                    if s.route.demo: raise ValueError("Demo route is read-only.")
                    s.save()
            except (ValueError,KeyError,UnicodeError) as exc:
                if s.video: s.video.delete(save=False)
                form.add_error(None,"Invalid GPS or route. Use the example CSV.")
            except Exception:
                if s.video: s.video.delete(save=False)
                logging.exception("Upload failed")
                form.add_error(None,"Could not save survey. Check server logs.")
            else: return redirect("review",s.pk)
    return render(request,"upload.html",{"form":form})

def owned(request,pk,allow_demo=False):
    q=Survey.objects.filter(Q(owner=request.user)|Q(route__demo=True)) if allow_demo else Survey.objects.filter(owner=request.user,route__demo=False)
    return get_object_or_404(q.select_related("route"),pk=pk)

@login_required
def review(request,pk):
    s=owned(request,pk,allow_demo=True)
    if request.method=="POST":
        if s.route.demo or s.state!="complete": return HttpResponse(status=403)
        e=get_object_or_404(s.events,pk=request.POST.get("event"))
        k,status,severity=request.POST.get("kind"),request.POST.get("status"),request.POST.get("severity")
        if k not in KINDS or status not in ("confirmed","ignored","pending") or severity not in ("1","2","3"):
            return HttpResponse("Invalid review",status=400)
        e.kind,e.status,e.severity,e.reviewed_at=k,status,0 if k=="Clear" else int(severity),timezone.now()
        e.save()
        messages.success(request,f"Saved observation at {e.second:g}s")
        return redirect(f"{request.path}?details=1#evidence-review")
    events = list(s.events.order_by("second"))
    summary = video_summary(s, events) if s.state == "complete" else None
    return render(request, "review.html", dict(s=s, kinds=KINDS, events=events,
        levels=[1,2,3], summary=summary, show_details=request.GET.get("details") == "1"))

@login_required
def status(request,pk):
    s=owned(request,pk,allow_demo=True)
    return JsonResponse(dict(state=s.state,progress=s.progress,error=s.error))

@login_required
def video(request,pk):
    s=owned(request,pk)
    if not s.video: return HttpResponse(status=404)
    res=FileResponse(s.video.open("rb"),content_type="application/octet-stream",as_attachment=True,filename="survey-video"+s.video.name[s.video.name.rfind("."):])
    res["Cache-Control"]="private, no-store"
    return res

@login_required
def evidence(request,pk):
    e=get_object_or_404(Observation,survey__owner=request.user,pk=pk)
    if not e.evidence: return HttpResponse(status=404)
    res=FileResponse(e.evidence.open("rb"),content_type="image/jpeg")
    res["Cache-Control"]="private, no-store"
    return res

@login_required
@require_POST
def retry(request,pk):
    s=owned(request,pk)
    Survey.objects.filter(pk=s.pk,state="failed").update(state="queued",progress=0,error="")
    return redirect("review",pk)

@login_required
@require_POST
def share(request,pk):
    s=owned(request,pk)
    Survey.objects.filter(pk=s.pk).update(shared=request.POST.get("shared")=="yes")
    return redirect("review",pk)

@login_required
@require_POST
def remove(request,pk):
    s=owned(request,pk)
    with transaction.atomic():
        # Lock and claim against the worker; only permitted when no longer active.
        changed=Survey.objects.filter(pk=s.pk,state__in=["complete","failed","queued"]).update(state="deleting")
        if changed!=1: return HttpResponse("Processing in progress.",status=409)
        files=[e.evidence for e in s.events.all() if e.evidence]+([s.video] if s.video else [])
        s.delete()
        transaction.on_commit(lambda:[f.delete(save=False) for f in files])
    return redirect("home")

@login_required
def export(request):
    response=HttpResponse(content_type="text/csv")
    response["Content-Disposition"]='attachment; filename="observations.csv"'
    writer=csv.writer(response)
    writer.writerow(["route_id","recorded","seconds","lat","lng","kind","severity","status","ai_confidence","model_version"])
    for e in Observation.objects.filter(survey__owner=request.user).select_related("survey"):
        s=e.survey
        writer.writerow([s.route_id,s.recorded.isoformat(),e.second,e.lat,e.lng,e.kind,e.severity,e.status,e.confidence,s.model_version])
    return response

def health(request): return JsonResponse({"status":"ok"})
