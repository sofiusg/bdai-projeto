"""
Views da aplicação, organizadas por zona:

  - Site público: página inicial, listas e detalhe de serviços e profissionais, login e registo de utentes.
  - Área pessoal do utente: pode ver os seus exames e relatórios, marcar exames e editar o seu perfil.
  - Área de staff: painel de gestão e views genéricas de entidade (lista, detalhe, criar, editar, apagar).

O acesso a cada zona é protegido por mixins (staff ou utente com sessão iniciada).
"""

from datetime import date, time
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db.models import ProtectedError, Q
from django.shortcuts import redirect
from django.template import Variable, VariableDoesNotExist
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, FormView, ListView, TemplateView, UpdateView
from .config import ENTIDADES_CONFIG
from .forms import LoginForm, MarcacaoForm, PerfilForm, RegistoForm
from .models import Exame, Medico, Utente, TipoExame, Especialidade


# =============================================================================
# 1. PERMISSÕES E RESOLUÇÃO DE VALORES
# =============================================================================

class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Só utilizadores com 'staff status' (receção, médicos) entram na gestão."""

    def test_func(self):
        return self.request.user.is_staff


class ResolverValorMixin:
    """Funções comuns às listas e aos detalhes para ler e formatar valores."""

    @staticmethod
    def resolver(obj, caminho):
        """
        Lê um atributo a partir de um caminho com pontos, por exemplo
        'especialidade.nome'. Também chama métodos como 'get_sexo_display'.
        Devolve None se o caminho não existir.
        """
        try:
            return Variable(caminho).resolve(obj)
        except (VariableDoesNotExist, AttributeError):
            return None

    @staticmethod
    def formatar(valor):
        """Vazio vira '—', as datas ficam em dd/mm/aaaa e as horas em hh:mm."""
        if valor in (None, ""):
            return "—"
        if isinstance(valor, date):
            return valor.strftime("%d/%m/%Y")
        if isinstance(valor, time):
            return valor.strftime("%H:%M")
        return valor


class EntidadeConfigMixin(StaffRequiredMixin):
    """Liga uma view genérica a uma entrada de ENTIDADES_CONFIG."""

    url_prefix = None

    def get_prefix(self):
        prefixo = self.kwargs.get("entidade") or self.url_prefix
        if prefixo not in ENTIDADES_CONFIG:
            raise KeyError(f"Entidade não configurada: {prefixo!r}")
        return prefixo

    def get_config(self):
        return ENTIDADES_CONFIG[self.get_prefix()]

    def get_model(self):
        return self.model or self.get_config()["model"]

    def get_queryset(self):
        if self.queryset is not None:
            return super().get_queryset()
        return self.get_model().objects.all()


# =============================================================================
# 2. PAINEL DE GESTÃO (STAFF) E VIEWS GENÉRICAS
# =============================================================================

class AreaStaffView(StaffRequiredMixin, TemplateView):
    """Painel da gestão: o que há para fazer hoje e atalhos para cada entidade."""

    template_name = "staff/area_staff.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hoje = timezone.localdate()

        exames = Exame.objects.select_related("utente", "tipo_exame", "equipamento")
        agendados = exames.filter(estado="agendado", data__gte=hoje)
        sem_relatorio = exames.filter(estado="realizado", relatorio__isnull=True)

        context.update({
            "exames_hoje": exames.filter(data=hoje).count(),
            "agendados": agendados.count(),
            "total_sem_relatorio": sem_relatorio.count(),
            "proximos": agendados.order_by("data", "hora")[:5],
            "sem_relatorio": sem_relatorio.order_by("data", "hora")[:5],
            "contagens": [
                (cfg["nome_plural"], cfg["model"].objects.count(), f"{prefixo}_list", cfg["icone"])
                for prefixo, cfg in ENTIDADES_CONFIG.items()
            ],
        })
        return context


class EntidadeListView(EntidadeConfigMixin, ResolverValorMixin, ListView):
    """Lista genérica com pesquisa (?q=), filtros e ações por linha."""

    template_name = "staff/lista_generica.html"
    context_object_name = "object_list"

    def _lista_cfg(self):
        return self.get_config().get("lista", {})

    def get_queryset(self):
        cfg = self._lista_cfg()
        queryset = super().get_queryset()

        if select_rel := cfg.get("select_related"):
            queryset = queryset.select_related(*select_rel)
        if prefetch_rel := cfg.get("prefetch_related"):
            queryset = queryset.prefetch_related(*prefetch_rel)

        q = self.request.GET.get("q", "").strip()
        pesquisa = cfg.get("pesquisa", [])
        if q and pesquisa:
            condicao = Q()
            for campo in pesquisa:
                condicao |= Q(**{f"{campo}__icontains": q})
            queryset = queryset.filter(condicao)

        for param, _rotulo, _opcoes, campo_orm in cfg.get("filtros", []):
            valor = self.request.GET.get(param, "")
            if valor:
                queryset = queryset.filter(**{campo_orm: valor})

        return queryset

    def _filtros_para_template(self, filtros):
        resultado = []
        for param, rotulo, opcoes, _campo_orm in filtros:
            selecionado = self.request.GET.get(param, "")
            if callable(opcoes):
                opcoes = opcoes()
            lista = []
            for opcao in opcoes:
                valor, texto = (
                    opcao if isinstance(opcao, (tuple, list)) else (opcao.pk, str(opcao))
                )
                lista.append({
                    "valor": valor,
                    "texto": texto,
                    "marcado": str(valor) == selecionado,
                })
            resultado.append({"param": param, "rotulo": rotulo, "opcoes": lista})
        return resultado

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        p = self.get_prefix()
        ent_cfg = self.get_config()
        cfg = self._lista_cfg()
        colunas = cfg.get("colunas", [])

        context.update({
            "titulo": ent_cfg["nome_plural"],
            "icone": ent_cfg["icone"],
            "placeholder": cfg.get("placeholder", "Pesquisar..."),
            "list_url": reverse(f"{p}_list"),
            "create_url": reverse(f"{p}_create"),
            "cabecalhos": [coluna[0] for coluna in colunas],
            "filtros": self._filtros_para_template(cfg.get("filtros", [])),
            "q": self.request.GET.get("q", ""),
            "linhas": [
                {
                    "celulas": [
                        self.formatar(self.resolver(obj, coluna[1])) for coluna in colunas
                    ],
                    "detail_url": reverse(f"{p}_detail", args=[obj.pk]),
                    "update_url": reverse(f"{p}_edit", args=[obj.pk]),
                    "delete_url": reverse(f"{p}_delete", args=[obj.pk]),
                }
                for obj in context["object_list"]
            ],
        })
        return context


class EntidadeDetailView(EntidadeConfigMixin, ResolverValorMixin, DetailView):
    """Detalhe genérico de um registo com campos, ligações e relações."""

    template_name = "staff/detalhe_generico.html"
    badge_cores = {
        "realizado": "success",
        "agendado": "warning",
        "cancelado": "danger",
    }

    def _detalhe_cfg(self):
        return self.get_config().get("detalhe", {})

    def get_template_names(self):
        custom = self._detalhe_cfg().get("template_name")
        return [custom] if custom else [self.template_name]

    def get_titulo(self, obj):
        titulo_fn = self._detalhe_cfg().get("titulo_fn")
        if callable(titulo_fn):
            return titulo_fn(obj)
        return str(obj)

    def _campos_para_template(self, obj, campos_cfg):
        campos = []
        for rotulo, caminho, *link in campos_cfg:
            url = None
            if link:
                caminho_objeto = link[1] if len(link) > 1 else caminho
                alvo = self.resolver(obj, caminho_objeto)
                if alvo is not None and getattr(alvo, "pk", None):
                    url = reverse(link[0], args=[alvo.pk])
            campos.append({
                "rotulo": rotulo,
                "valor": self.formatar(self.resolver(obj, caminho)),
                "url": url,
            })
        return campos

    def _badge_para_template(self, obj, badge_campo):
        if not badge_campo:
            return None
        bruto = getattr(obj, badge_campo, "")
        texto = self.resolver(obj, f"get_{badge_campo}_display") or bruto
        return {
            "texto": texto,
            "cor": self.badge_cores.get(str(bruto).lower(), "secondary"),
        }

    def _relacionados_para_template(self, obj, relacionados_cfg):
        return [
            {
                "titulo": titulo,
                "itens": [
                    {"texto": str(item), "url": reverse(url_name, args=[item.pk])}
                    for item in getattr(obj, relacao).all()
                ],
            }
            for titulo, relacao, url_name in relacionados_cfg
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = self.object
        p = self.get_prefix()
        ent_cfg = self.get_config()
        cfg = self._detalhe_cfg()
        imagem_campo = cfg.get("imagem_campo")
        imagem = getattr(obj, imagem_campo, None) if imagem_campo else None

        # botão "Adicionar relatório": só em exames realizados que ainda não têm relatório
        criar_relatorio_url = None
        if isinstance(obj, Exame) and not getattr(obj, "relatorio", None) and obj.estado == "realizado":
            criar_relatorio_url = f"{reverse('relatorio_create')}?exame={obj.pk}"

        context.update({
            "titulo": self.get_titulo(obj),
            "icone": ent_cfg["icone"],
            "campos": self._campos_para_template(obj, cfg.get("campos", [])),
            "imagem": imagem or None,
            "badge": self._badge_para_template(obj, cfg.get("badge_campo")),
            "relacionados": self._relacionados_para_template(obj, cfg.get("relacionados", [])),
            "list_url": reverse(f"{p}_list"),
            "edit_url": reverse(f"{p}_edit", args=[obj.pk]),
            "delete_url": reverse(f"{p}_delete", args=[obj.pk]),
            "criar_relatorio_url": criar_relatorio_url,
        })
        return context


class EntidadeFormBaseMixin(EntidadeConfigMixin):
    """Base partilhada por criar e editar."""

    template_name = "staff/form_generico.html"

    def get_form_class(self):
        return self.form_class or self.get_config()["form_class"]

    def get_success_url(self):
        return reverse(f"{self.get_prefix()}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cfg = self.get_config()
        context["titulo"] = cfg["nome_singular"]
        context["icone"] = cfg["icone"]
        context["cancel_url"] = reverse(f"{self.get_prefix()}_list")
        return context


class EntidadeCreateView(EntidadeFormBaseMixin, CreateView):
    """Criação genérica de qualquer entidade configurada."""

    def get_initial(self):
        initial = super().get_initial()
        for parametro in self.get_config().get("parametros_iniciais", []):
            valor = self.request.GET.get(parametro)
            if valor:
                initial[parametro] = valor
        return initial


class EntidadeUpdateView(EntidadeFormBaseMixin, UpdateView):
    """Edição genérica de qualquer entidade configurada."""


class EntidadeDeleteView(EntidadeConfigMixin, DeleteView):
    """Remoção genérica com tratamento amigável de ProtectedError."""

    template_name = "staff/confirm_delete.html"

    def get_success_url(self):
        return reverse(f"{self.get_prefix()}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        p = self.get_prefix()
        context["cancel_url"] = reverse(f"{p}_detail", args=[self.object.pk])
        context["list_url"] = reverse(f"{p}_list")
        return context

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError as exc:
            protegidos = list(exc.protected_objects)
            relacionados = [(obj._meta.verbose_name, obj) for obj in protegidos[:10]]
            context = self.get_context_data(
                erro=True,
                relacionados=relacionados,
                total=len(protegidos),
            )
            return self.render_to_response(context)


# =============================================================================
# 3. SITE PÚBLICO E ÁREA PESSOAL
# =============================================================================

class InicioView(TemplateView):
    """Página única com as secções Sobre, Profissionais e Serviços."""

    template_name = "publico/inicio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        servicos = TipoExame.objects.order_by("nome")
        medicos = Medico.objects.select_related("especialidade").order_by("nome")
        especialidades = Especialidade.objects.order_by("nome")

        context.update({
            "servicos": servicos[:4],
            "total_servicos": servicos.count(),
            "medicos": medicos[:4],
            "total_profissionais": medicos.count(),
            "especialidades": especialidades[:4],
            "total_especialidades": especialidades.count(),
            "total_exames": Exame.objects.filter(estado="realizado").count(),
            "total_utentes": Utente.objects.count(),
        })
        return context


class EntrarView(LoginView):
    template_name = "publico/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@login_required
def redirecionar(request):
    """Depois do login: staff vai para a área de staff, utentes para a área pessoal."""
    if request.user.is_staff:
        return redirect("area_staff")
    return redirect("area_pessoal")


class ProfissionalDetalheView(DetailView):
    """Página pública de um profissional (sem cédula, email ou telefone)."""

    model = Medico
    template_name = "publico/profissional_detail.html"
    context_object_name = "medico"


class ProfissionalListView(ListView):
    """Lista pública de todos os profissionais, com pesquisa."""

    model = Medico
    template_name = "publico/profissional_lista.html"
    context_object_name = "medicos"

    def get_queryset(self):
        queryset = super().get_queryset().select_related("especialidade").order_by("nome")
        q = self.request.GET.get("q", "").strip()
        if q:
            queryset = queryset.filter(Q(nome__icontains=q) | Q(especialidade__nome__icontains=q))
        return queryset


class ServicoDetalheView(DetailView):
    """Página pública de um serviço (tipo de exame)."""

    model = TipoExame
    template_name = "publico/servico_detail.html"
    context_object_name = "servico"


class ServicoListView(ListView):
    """Lista pública de todos os serviços, com pesquisa."""

    model = TipoExame
    template_name = "publico/servico_lista.html"
    context_object_name = "servicos"

    def get_queryset(self):
        queryset = super().get_queryset().order_by("nome")
        q = self.request.GET.get("q", "").strip()
        if q:
            queryset = queryset.filter(Q(nome__icontains=q) | Q(descricao__icontains=q))
        return queryset


class EspecialidadeDetalheView(DetailView):
    """Página pública de uma especialidade e dos respetivos profissionais."""
    model = Especialidade
    template_name = "publico/especialidade_detalhe.html"
    context_object_name = "especialidade"

    def get_queryset(self):
        return super().get_queryset().prefetch_related("medicos")


class EspecialidadeListView(ListView):
    """Lista pública de especialidades, com pesquisa."""
    model = Especialidade
    template_name = "publico/especialidade_lista.html"
    context_object_name = "especialidades"

    def get_queryset(self):
        queryset = super().get_queryset().order_by("nome")
        # pesquisa pela caixa de texto da página (?q=...), como nos serviços
        q = self.request.GET.get("q", "").strip()
        if q:
            queryset = queryset.filter(Q(nome__icontains=q) | Q(descricao__icontains=q))
        return queryset

class RegistoView(FormView):
    """Criação de conta de utente; no fim, a pessoa fica logo autenticada."""

    template_name = "publico/registo.html"
    form_class = RegistoForm
    success_url = reverse_lazy("area_pessoal")

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Conta criada com sucesso. Bem-vindo!")
        return super().form_valid(form)


class UtenteRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Só utilizadores ligados a um utente."""

    def test_func(self):
        return hasattr(self.request.user, "utente")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.warning(self.request, "Esta área é só para utentes.")
            return redirect("inicio")
        return super().handle_no_permission()


class ExamesDoUtenteMixin(UtenteRequiredMixin):
    """Só devolve os exames do próprio utente (o de outro dá 404)."""

    def get_queryset(self):
        return (
            Exame.objects.filter(utente=self.request.user.utente)
            .select_related("tipo_exame", "equipamento")
            .order_by("-data", "-hora")
        )


class AreaPessoalView(ExamesDoUtenteMixin, ListView):
    template_name = "pessoal/area_pessoal.html"
    context_object_name = "exames"


class ExameDetalheView(ExamesDoUtenteMixin, DetailView):
    template_name = "pessoal/exame_detail.html"
    context_object_name = "exame"


class MarcarExameView(UtenteRequiredMixin, CreateView):
    model = Exame
    form_class = MarcacaoForm
    template_name = "pessoal/marcacao.html"
    success_url = reverse_lazy("area_pessoal")

    def get_form_kwargs(self):
        # o formulário precisa de saber quem está a marcar
        kwargs = super().get_form_kwargs()
        kwargs["utente"] = self.request.user.utente
        return kwargs

    def form_valid(self, form):
        form.instance.utente = self.request.user.utente
        form.instance.equipamento = form.equipamento
        form.instance.estado = "agendado"
        messages.success(
            self.request,
            f"Exame marcado para {form.instance.data:%d/%m/%Y} às {form.instance.hora:%H:%M}.",
        )
        return super().form_valid(form)

    def get_initial(self):
        initial = super().get_initial()
        tipo = self.request.GET.get("tipo_exame")
        if tipo:
            initial["tipo_exame"] = tipo
        return initial


class PerfilView(UtenteRequiredMixin, UpdateView):
    """O utente vê e edita os seus próprios dados."""

    form_class = PerfilForm
    template_name = "pessoal/perfil.html"
    success_url = reverse_lazy("area_perfil")

    def get_object(self, queryset=None):
        return self.request.user.utente

    def form_valid(self, form):
        messages.success(self.request, "Dados atualizados.")
        return super().form_valid(form)