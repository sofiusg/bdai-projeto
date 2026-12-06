from django.urls import include, path
from django.contrib import admin

urlpatterns = [
    path("admin/", admin.site.urls),
    path("gestao/", include("clinica.urls_gestao")),
    path("area-pessoal/", include("clinica.urls_pessoal")),
    path("", include("clinica.urls_publico")),
]