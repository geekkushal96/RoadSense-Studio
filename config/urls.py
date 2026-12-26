from django.urls import path
from django.contrib.auth import views as auth_views
from django.contrib import admin
from roads import views
urlpatterns=[
    path("",views.home,name="home"),
    path("login/",auth_views.LoginView.as_view(redirect_authenticated_user=True),name="login"),
    path("logout/",auth_views.LogoutView.as_view(),name="logout"),
    path("register/",views.register,name="register"),
    path("upload/",views.upload,name="upload"),
    path("survey/<int:pk>/",views.review,name="review"),
    path("survey/<int:pk>/status/",views.status,name="status"),
    path("survey/<int:pk>/retry/",views.retry,name="retry"),
    path("survey/<int:pk>/share/",views.share,name="share"),
    path("clip/<int:pk>/",views.video,name="video"),
    path("evidence/<int:pk>/",views.evidence,name="evidence"),
    path("remove/<int:pk>/",views.remove,name="remove"),
    path("api/routes/",views.api),
    path("export/",views.export),
    path("health/",views.health),
    path("admin/",admin.site.urls),
]
