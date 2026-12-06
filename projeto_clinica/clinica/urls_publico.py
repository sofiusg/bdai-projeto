from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views as v
from . import views_pessoal as vp

urlpatterns = [
    path("", vp.InicioView.as_view(), name="inicio"),
    path("entrar/", vp.EntrarView.as_view(), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("redirecionar/", vp.redirecionar, name="redirecionar"),
    path("profissionais/<int:pk>/", v.ProfissionalDetalheView.as_view(), name="profissional_detail"),
    path("servicos/<int:pk>/", v.ServicoDetalheView.as_view(), name="servico_detail"),
    path("registar/", v.RegistoView.as_view(), name="registo"),
    path("perfil/", vp.PerfilView.as_view(), name="area_perfil"),
]