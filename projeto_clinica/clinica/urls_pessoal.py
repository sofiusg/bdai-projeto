from django.urls import path
from . import views_pessoal as vp

urlpatterns = [
    path("", vp.AreaPessoalView.as_view(), name="area_pessoal"),
    path("exames/<int:pk>/", vp.ExameDetalheView.as_view(), name="area_exame"),
    path("marcar/", vp.MarcarExameView.as_view(), name="area_marcar"),
]