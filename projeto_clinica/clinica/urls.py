"""
Rotas da aplicação, agrupadas por zona: 

    - admin do Django, 
    - site público,
    - área pessoal do utente,
    - área de staff.

As rotas das entidades são geradas em ciclo a partir de config.py, com os nomes <prefixo>_list, _create, _detail, _edit e _delete.
"""

from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path, include

from . import views
from .config import ENTIDADES_CONFIG


def _entidade_patterns():
    patterns = []
    for prefixo, cfg in ENTIDADES_CONFIG.items():
        slug = cfg["url_slug"]
        patterns.extend([
            path(
                f"{slug}/",
                views.EntidadeListView.as_view(url_prefix=prefixo),
                name=f"{prefixo}_list",
            ),
            path(
                f"{slug}/add/",
                views.EntidadeCreateView.as_view(url_prefix=prefixo),
                name=f"{prefixo}_create",
            ),
            path(
                f"{slug}/<str:pk>/",
                views.EntidadeDetailView.as_view(url_prefix=prefixo),
                name=f"{prefixo}_detail",
            ),
            path(
                f"{slug}/<str:pk>/edit/",
                views.EntidadeUpdateView.as_view(url_prefix=prefixo),
                name=f"{prefixo}_edit",
            ),
            path(
                f"{slug}/<str:pk>/delete/",
                views.EntidadeDeleteView.as_view(url_prefix=prefixo),
                name=f"{prefixo}_delete",
            ),
        ])
    return patterns


urlpatterns = [
    # admin
    path("admin/", admin.site.urls),

    # site público
    path("", views.InicioView.as_view(), name="inicio"),
    path("entrar/", views.EntrarView.as_view(), name="login"),
    path("sair/", LogoutView.as_view(), name="logout"),
    path("redirecionar/", views.redirecionar, name="redirecionar"),
    path("profissionais/", views.ProfissionalListView.as_view(), name="profissional_lista"),
    path("profissionais/<str:pk>/", views.ProfissionalDetalheView.as_view(), name="profissional_detail"),
    path("servicos/", views.ServicoListView.as_view(), name="servico_lista"),
    path("servicos/<int:pk>/", views.ServicoDetalheView.as_view(), name="servico_detail"),
    path("especialidades-clinica/", views.EspecialidadeListView.as_view(), name="especialidade_lista"),
    path("especialidades-clinica/<int:pk>/", views.EspecialidadeDetalheView.as_view(), name="especialidade_detalhe"),
    path("registar/", views.RegistoView.as_view(), name="registo"),
    path("perfil/", views.PerfilView.as_view(), name="area_perfil"),

    # área pessoal do utente
    path("area-pessoal/", views.AreaPessoalView.as_view(), name="area_pessoal"),
    path("area-pessoal/exames/<int:pk>/", views.ExameDetalheView.as_view(), name="area_exame"),
    path("marcar/", views.MarcarExameView.as_view(), name="area_marcar"),

    # área de staff
    path("gestao/", views.AreaStaffView.as_view(), name="area_staff"),
    path("gestao/", include(_entidade_patterns())),
]