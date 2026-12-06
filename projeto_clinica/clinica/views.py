"""
Views da aplicação Clínica de Imagiologia.

Organização do ficheiro:
    1. Configuração das entidades (usada na página inicial)
    2. Mixins reutilizáveis (listas, detalhes, formulários, apagar)
    3. Views de cada entidade (lista, detalhe, criar/editar, apagar)

Convenção de nomes de URL (definida no urls.py), para cada <prefixo>:
    <prefixo>_list, <prefixo>_create, <prefixo>_detail,
    <prefixo>_edit, <prefixo>_delete
"""
from datetime import date
from django.utils import timezone
from django.db.models import ProtectedError, Q
from django.template import Variable, VariableDoesNotExist
from django.urls import reverse, reverse_lazy
from django.views.generic import (CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView, FormView)
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .forms import (EquipamentoForm, EspecialidadeForm, ExameForm, MedicoForm, PacienteForm, RelatorioForm, TipoExameForm, RegistoForm, PerfilForm)
from .models import (Equipamento, Especialidade, Exame, Medico, Paciente, Relatorio, TipoExame)


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Só utilizadores com 'staff status' (receção, médicos) entram na gestão."""
    def test_func(self):
        return self.request.user.is_staff

# =============================================================================
# 1. CONFIGURAÇÃO DAS ENTIDADES
# =============================================================================

# (nome no plural, modelo, prefixo das URLs, ícone Bootstrap)
# Para acrescentar uma entidade ao menu inicial, basta acrescentar uma linha.
ENTIDADES = [
    ("Especialidades", Especialidade, "especialidade", "bi-bookmark-star"),
    ("Médicos", Medico, "medico", "bi-person-badge"),
    ("Pacientes", Paciente, "paciente", "bi-people"),
    ("Relatórios", Relatorio, "relatorio", "bi-file-earmark-medical"),
    ("Tipos de exame", TipoExame, "tipoexame", "bi-list-check"),
    ("Equipamentos", Equipamento, "equipamento", "bi-cpu"),
    ("Exames", Exame, "exame", "bi-clipboard2-pulse"),
]


class HomeView(StaffRequiredMixin, TemplateView):
    """Painel da gestão: o que há para fazer hoje e atalhos para cada entidade."""
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hoje = timezone.localdate()

        exames = Exame.objects.select_related("paciente", "tipo_exame", "equipamento")
        agendados = exames.filter(estado="agendado", data__gte=hoje)
        sem_relatorio = exames.filter(estado="realizado", relatorio__isnull=True)

        context.update({
            # indicadores
            "exames_hoje": exames.filter(data=hoje).count(),
            "agendados": agendados.count(),
            "total_sem_relatorio": sem_relatorio.count(),
            # listas curtas
            "proximos": agendados.order_by("data")[:5],
            "sem_relatorio": sem_relatorio.order_by("data")[:5],
            # (nome, total, nome da URL da lista, ícone)
            "contagens": [
                (nome, modelo.objects.count(), f"{prefixo}_list", icone)
                for nome, modelo, prefixo, icone in ENTIDADES
            ],
        })
        return context


# =============================================================================
# 2. MIXINS REUTILIZÁVEIS
# =============================================================================

class ResolverValorMixin:
    """Funções comuns às listas e aos detalhes para ler e formatar valores."""

    @staticmethod
    def resolver(obj, caminho):
        """
        Lê um atributo a partir de um caminho com pontos, por exemplo
        "especialidade.nome". Também chama métodos como "get_sexo_display".
        Devolve None se o caminho não existir.
        """
        try:
            return Variable(caminho).resolve(obj)
        except (VariableDoesNotExist, AttributeError):
            return None

    @staticmethod
    def formatar(valor):
        """Vazio vira "—" e as datas ficam em dd/mm/aaaa."""
        if valor in (None, ""):
            return "—"
        if isinstance(valor, date):
            return valor.strftime("%d/%m/%Y")
        return valor


class ListaGenericaMixin(StaffRequiredMixin, ResolverValorMixin):
    """
    Mostra uma lista com pesquisa, filtros e botões de ação, usando sempre
    o template "lista_generica.html". Cada entidade só define a configuração.

    Atributos a definir em cada view:
        titulo, icone, url_prefix, placeholder
        colunas:  [("Cabeçalho", "caminho.do.atributo"), ...]
                  (a primeira coluna é um link para o detalhe)
        pesquisa: campos onde procura o texto da caixa de pesquisa (?q=)
        filtros:  [("parametro_GET", "Texto de 'todos'", opcoes, "campo_orm")]
                  opcoes pode ser uma lista de pares (valor, texto) ou um
                  queryset passado SEM parênteses (ex.: Medico.objects.all)
        select_related / prefetch_related: otimização das consultas
    """
    template_name = "lista_generica.html"
    titulo = ""
    icone = "bi-list"
    url_prefix = ""
    placeholder = "Pesquisar..."
    colunas = []
    pesquisa = []
    filtros = []
    select_related = []
    prefetch_related = []

    # ---- Dados: pesquisa e filtros aplicados à base de dados ----

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.select_related:
            queryset = queryset.select_related(*self.select_related)
        if self.prefetch_related:
            queryset = queryset.prefetch_related(*self.prefetch_related)

        # Pesquisa por parte do texto em qualquer um dos campos indicados
        q = self.request.GET.get("q", "").strip()
        if q and self.pesquisa:
            condicao = Q()
            for campo in self.pesquisa:
                condicao |= Q(**{f"{campo}__icontains": q})
            queryset = queryset.filter(condicao)

        # Filtros dos menus de seleção
        for param, _rotulo, _opcoes, campo_orm in self.filtros:
            valor = self.request.GET.get(param, "")
            if valor:
                queryset = queryset.filter(**{campo_orm: valor})
        return queryset

    # ---- Apresentação: dados preparados para o template ----

    def _filtros_para_template(self):
        """Transforma os filtros em dicionários prontos a desenhar."""
        resultado = []
        for param, rotulo, opcoes, _campo_orm in self.filtros:
            selecionado = self.request.GET.get(param, "")
            if callable(opcoes):
                opcoes = opcoes()
            lista = []
            for opcao in opcoes:
                # pares (valor, texto) ou objetos de modelo
                valor, texto = (opcao if isinstance(opcao, (tuple, list))
                                else (opcao.pk, str(opcao)))
                lista.append({"valor": valor, "texto": texto,
                              "marcado": str(valor) == selecionado})
            resultado.append({"param": param, "rotulo": rotulo, "opcoes": lista})
        return resultado

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        p = self.url_prefix
        context.update({
            "titulo": self.titulo,
            "icone": self.icone,
            "placeholder": self.placeholder,
            "list_url": reverse(f"{p}_list"),
            "create_url": reverse(f"{p}_create"),
            "cabecalhos": [coluna[0] for coluna in self.colunas],
            "filtros": self._filtros_para_template(),
            "q": self.request.GET.get("q", ""),
            "linhas": [
                {
                    "celulas": [self.formatar(self.resolver(obj, coluna[1]))
                                for coluna in self.colunas],
                    "detail_url": reverse(f"{p}_detail", args=[obj.pk]),
                    "update_url": reverse(f"{p}_edit", args=[obj.pk]),
                    "delete_url": reverse(f"{p}_delete", args=[obj.pk]),
                }
                for obj in context["object_list"]
            ],
        })
        return context


class DetalheGenericoMixin(StaffRequiredMixin, ResolverValorMixin):
    """
    Mostra o detalhe de um registo com o template "detalhe_generico.html".

    Atributos a definir em cada view:
        icone, url_prefix
        campos: [("Rótulo", "caminho.valor"), ...]
                Para o valor ser um link para outro registo, acrescenta o nome
                da URL de detalhe e, se necessário, o caminho do objeto:
                ("Paciente", "paciente.nome", "paciente_detail", "paciente")
        imagem_campo: nome do campo de imagem (ex.: "foto")
        badge_campo:  nome do campo mostrado como etiqueta colorida (ex.: "estado")
        relacionados: [("Título", "nome_da_relação", "url_detail_dos_itens")]
    """
    template_name = "detalhe_generico.html"
    icone = "bi-info-circle"
    url_prefix = ""
    campos = []
    imagem_campo = None
    badge_campo = None
    relacionados = []
    # cor do badge consoante o valor guardado (os restantes ficam cinzentos)
    badge_cores = {"realizado": "success", "agendado": "warning", "cancelado": "danger"}

    def get_titulo(self, obj):
        """Título da página. Pode ser redefinido em cada view."""
        return str(obj)

    def _campos_para_template(self, obj):
        campos = []
        for rotulo, caminho, *link in self.campos:
            url = None
            if link:
                # link = [nome_da_url] ou [nome_da_url, caminho_do_objeto]
                caminho_objeto = link[1] if len(link) > 1 else caminho
                alvo = self.resolver(obj, caminho_objeto)
                if alvo is not None and getattr(alvo, "pk", None):
                    url = reverse(link[0], args=[alvo.pk])
            campos.append({"rotulo": rotulo,
                           "valor": self.formatar(self.resolver(obj, caminho)),
                           "url": url})
        return campos

    def _badge_para_template(self, obj):
        if not self.badge_campo:
            return None
        bruto = getattr(obj, self.badge_campo, "")
        texto = self.resolver(obj, f"get_{self.badge_campo}_display") or bruto
        return {"texto": texto,
                "cor": self.badge_cores.get(str(bruto).lower(), "secondary")}

    def _relacionados_para_template(self, obj):
        return [
            {
                "titulo": titulo,
                "itens": [{"texto": str(item), "url": reverse(url_name, args=[item.pk])}
                          for item in getattr(obj, relacao).all()],
            }
            for titulo, relacao, url_name in self.relacionados
        ]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = self.object
        p = self.url_prefix
        imagem = getattr(obj, self.imagem_campo, None) if self.imagem_campo else None
        context.update({
            "titulo": self.get_titulo(obj),
            "icone": self.icone,
            "campos": self._campos_para_template(obj),
            "imagem": imagem or None,
            "badge": self._badge_para_template(obj),
            "relacionados": self._relacionados_para_template(obj),
            "list_url": reverse(f"{p}_list"),
            "edit_url": reverse(f"{p}_edit", args=[obj.pk]),
            "delete_url": reverse(f"{p}_delete", args=[obj.pk]),
        })
        return context


class FormularioMixin(StaffRequiredMixin):
    """
    Base dos formulários de criar/editar, com o template "form_generico.html".
    O destino após guardar e o botão "Cancelar" apontam para a lista da entidade.
    """
    template_name = "form_generico.html"
    titulo = ""
    icone = "bi-pencil-square"
    url_prefix = ""

    def get_success_url(self):
        return reverse(f"{self.url_prefix}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo"] = self.titulo
        context["icone"] = self.icone
        context["cancel_url"] = reverse(f"{self.url_prefix}_list")
        return context


class ValoresIniciaisGETMixin:
    """
    Preenche campos do formulário a partir do endereço.
    Ex.: /exames/novo/?paciente=3 abre o formulário com o paciente 3 escolhido.
    """
    parametros_iniciais = []

    def get_initial(self):
        initial = super().get_initial()
        for parametro in self.parametros_iniciais:
            valor = self.request.GET.get(parametro)
            if valor:
                initial[parametro] = valor
        return initial


class ProtegidoDeleteView(StaffRequiredMixin, DeleteView):
    """
    Pede confirmação antes de apagar. Se o registo estiver protegido por
    outros registos (on_delete=PROTECT), mostra quais em vez de dar erro.
    """
    template_name = "confirm_delete.html"
    url_prefix = ""

    def get_success_url(self):
        return reverse(f"{self.url_prefix}_list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # "Cancelar" volta ao detalhe do registo; "Voltar à lista" à listagem
        context["cancel_url"] = reverse(f"{self.url_prefix}_detail", args=[self.object.pk])
        context["list_url"] = reverse(f"{self.url_prefix}_list")
        return context

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ProtectedError as e:
            # pares (tipo de registo, registo), ex.: ("médico", "Ana Carvalho")
            relacionados = [(obj._meta.verbose_name, obj) for obj in e.protected_objects]
            context = self.get_context_data(
                erro=True, relacionados=relacionados[:10], total=len(relacionados))
            return self.render_to_response(context)


# =============================================================================
# 3. VIEWS DE CADA ENTIDADE
#    Em cada secção: lista, detalhe, formulário (criar/editar) e apagar.
# =============================================================================

# ----------------------------- Especialidade ---------------------------------

class EspecialidadeListView(ListaGenericaMixin, ListView):
    model = Especialidade
    titulo = "Especialidades"
    icone = "bi-bookmark-star"
    url_prefix = "especialidade"
    placeholder = "Pesquisar por nome..."
    colunas = [("Nome", "nome"), ("Descrição", "descricao")]
    pesquisa = ["nome"]


class EspecialidadeDetailView(DetalheGenericoMixin, DetailView):
    model = Especialidade
    icone = "bi-bookmark-star"
    url_prefix = "especialidade"
    campos = [("Nome", "nome"), ("Descrição", "descricao")]
    relacionados = [("Médicos desta especialidade", "medicos", "medico_detail")]


class EspecialidadeFormMixin(FormularioMixin):
    """Configuração partilhada por criar e editar."""
    model = Especialidade
    form_class = EspecialidadeForm
    titulo = "especialidade"
    icone = "bi-bookmark-star"
    url_prefix = "especialidade"


class EspecialidadeCreateView(EspecialidadeFormMixin, CreateView):
    pass


class EspecialidadeUpdateView(EspecialidadeFormMixin, UpdateView):
    pass


class EspecialidadeDeleteView(ProtegidoDeleteView):
    model = Especialidade
    url_prefix = "especialidade"


# --------------------------------- Médico ------------------------------------

class MedicoListView(ListaGenericaMixin, ListView):
    model = Medico
    titulo = "Médicos"
    icone = "bi-person-badge"
    url_prefix = "medico"
    placeholder = "Nome ou nº de cédula..."
    colunas = [("Nome", "nome"), ("Cédula", "num_cedula"),
               ("Especialidade", "especialidade.nome"),
               ("Email", "email"), ("Telefone", "telefone")]
    pesquisa = ["nome", "num_cedula"]
    filtros = [("especialidade", "Todas as especialidades",
                Especialidade.objects.all, "especialidade_id")]
    select_related = ["especialidade"]


class MedicoDetailView(DetalheGenericoMixin, DetailView):
    model = Medico
    icone = "bi-person-badge"
    url_prefix = "medico"
    imagem_campo = "foto"
    campos = [
        ("Nº de cédula", "num_cedula"),
        ("Especialidade", "especialidade.nome", "especialidade_detail", "especialidade"),
        ("Email", "email"),
        ("Telefone", "telefone"),
    ]
    relacionados = [("Relatórios assinados", "relatorios", "relatorio_detail")]


class MedicoFormMixin(FormularioMixin):
    model = Medico
    form_class = MedicoForm
    titulo = "médico"
    icone = "bi-person-badge"
    url_prefix = "medico"


class MedicoCreateView(MedicoFormMixin, CreateView):
    pass


class MedicoUpdateView(MedicoFormMixin, UpdateView):
    pass


class MedicoDeleteView(ProtegidoDeleteView):
    model = Medico
    url_prefix = "medico"


# -------------------------------- Paciente -----------------------------------

class PacienteListView(ListaGenericaMixin, ListView):
    model = Paciente
    titulo = "Pacientes"
    icone = "bi-people"
    url_prefix = "paciente"
    placeholder = "Nome ou nº de utente..."
    colunas = [("Nome", "nome"), ("Nº utente", "num_utente"),
               ("Nascimento", "data_nascimento"), ("Sexo", "get_sexo_display"),
               ("Telefone", "telefone")]
    pesquisa = ["nome", "num_utente"]
    filtros = [("sexo", "Todos os sexos", Paciente.SEXO_CHOICES, "sexo")]


class PacienteDetailView(DetalheGenericoMixin, DetailView):
    model = Paciente
    icone = "bi-people"
    url_prefix = "paciente"
    campos = [
        ("Nº de utente", "num_utente"),
        ("Data de nascimento", "data_nascimento"),
        ("Sexo", "get_sexo_display"),
        ("Telefone", "telefone"),
        ("Morada", "morada"),
    ]
    relacionados = [("Exames", "exame_set", "exame_detail")]


class PacienteFormMixin(FormularioMixin):
    model = Paciente
    form_class = PacienteForm
    titulo = "paciente"
    icone = "bi-people"
    url_prefix = "paciente"


class PacienteCreateView(PacienteFormMixin, CreateView):
    pass


class PacienteUpdateView(PacienteFormMixin, UpdateView):
    pass


class PacienteDeleteView(ProtegidoDeleteView):
    model = Paciente
    url_prefix = "paciente"


# -------------------------------- Relatório ----------------------------------

class RelatorioListView(ListaGenericaMixin, ListView):
    model = Relatorio
    titulo = "Relatórios"
    icone = "bi-file-earmark-medical"
    url_prefix = "relatorio"
    placeholder = "Paciente ou conclusão..."
    colunas = [("Paciente", "exame.paciente.nome"),
               ("Exame", "exame.tipo_exame.nome"),
               ("Médico", "medico.nome"), ("Data", "data"),
               ("Conclusão", "conclusao")]
    pesquisa = ["exame__paciente__nome", "conclusao"]
    filtros = [("medico", "Todos os médicos", Medico.objects.all, "medico_id")]
    select_related = ["medico", "exame__paciente", "exame__tipo_exame"]


class RelatorioDetailView(DetalheGenericoMixin, DetailView):
    model = Relatorio
    icone = "bi-file-earmark-medical"
    url_prefix = "relatorio"
    campos = [
        ("Exame", "exame.tipo_exame.nome", "exame_detail", "exame"),
        ("Paciente", "exame.paciente.nome", "paciente_detail", "exame.paciente"),
        ("Médico", "medico.nome", "medico_detail", "medico"),
        ("Data", "data"),
        ("Texto", "texto"),
        ("Conclusão", "conclusao"),
    ]

    def get_titulo(self, obj):
        return f"Relatório de {obj.exame.paciente.nome} — {obj.data:%d/%m/%Y}"


class RelatorioFormMixin(FormularioMixin):
    model = Relatorio
    form_class = RelatorioForm
    titulo = "relatório"
    icone = "bi-file-earmark-medical"
    url_prefix = "relatorio"


class RelatorioCreateView(ValoresIniciaisGETMixin, RelatorioFormMixin, CreateView):
    # permite abrir /relatorios/novo/?exame=5 com o exame já escolhido
    parametros_iniciais = ["exame"]


class RelatorioUpdateView(RelatorioFormMixin, UpdateView):
    pass


class RelatorioDeleteView(ProtegidoDeleteView):
    model = Relatorio
    url_prefix = "relatorio"


# ------------------------------ Tipo de exame --------------------------------

class TipoExameListView(ListaGenericaMixin, ListView):
    model = TipoExame
    titulo = "Tipos de exame"
    icone = "bi-list-check"
    url_prefix = "tipoexame"
    placeholder = "Nome ou descrição..."
    colunas = [("Nome", "nome"), ("Descrição", "descricao"),
               ("Duração (min)", "duracao_min"), ("Preço", "preco")]
    pesquisa = ["nome", "descricao"]


class TipoExameDetailView(DetalheGenericoMixin, DetailView):
    model = TipoExame
    icone = "bi-list-check"
    url_prefix = "tipoexame"
    campos = [
        ("Descrição", "descricao"),
        ("Duração (min)", "duracao_min"),
        ("Preço", "preco"),
    ]
    relacionados = [
        ("Equipamentos que realizam este exame", "equipamentos", "equipamento_detail"),
        ("Exames", "exames", "exame_detail"),
    ]


class TipoExameFormMixin(FormularioMixin):
    model = TipoExame
    form_class = TipoExameForm
    titulo = "tipo de exame"
    icone = "bi-list-check"
    url_prefix = "tipoexame"


class TipoExameCreateView(TipoExameFormMixin, CreateView):
    pass


class TipoExameUpdateView(TipoExameFormMixin, UpdateView):
    pass


class TipoExameDeleteView(ProtegidoDeleteView):
    model = TipoExame
    url_prefix = "tipoexame"


# ------------------------------- Equipamento ---------------------------------

class EquipamentoListView(ListaGenericaMixin, ListView):
    model = Equipamento
    titulo = "Equipamentos"
    icone = "bi-cpu"
    url_prefix = "equipamento"
    placeholder = "Nome, fabricante, modelo ou nº de série..."
    colunas = [("Nome", "nome"), ("Fabricante", "fabricante"),
               ("Modelo", "modelo"), ("Nº série", "num_serie"), ("Sala", "sala")]
    pesquisa = ["nome", "fabricante", "modelo", "num_serie"]
    # relação N:N: equipamentos que fazem o tipo de exame escolhido
    filtros = [("tipo", "Todos os tipos de exame",
                TipoExame.objects.all, "tipos_exame")]
    prefetch_related = ["tipos_exame"]


class EquipamentoDetailView(DetalheGenericoMixin, DetailView):
    model = Equipamento
    icone = "bi-cpu"
    url_prefix = "equipamento"
    imagem_campo = "foto"
    campos = [
        ("Fabricante", "fabricante"), ("Modelo", "modelo"),
        ("Nº de série", "num_serie"), ("Data de aquisição", "data_aquisicao"),
        ("Sala", "sala"),
    ]
    relacionados = [("Tipos de exame suportados", "tipos_exame", "tipoexame_detail"),
                    ("Exames realizados", "exames", "exame_detail")]


class EquipamentoFormMixin(FormularioMixin):
    model = Equipamento
    form_class = EquipamentoForm
    titulo = "equipamento"
    icone = "bi-cpu"
    url_prefix = "equipamento"


class EquipamentoCreateView(EquipamentoFormMixin, CreateView):
    pass


class EquipamentoUpdateView(EquipamentoFormMixin, UpdateView):
    pass


class EquipamentoDeleteView(ProtegidoDeleteView):
    model = Equipamento
    url_prefix = "equipamento"


# --------------------------------- Exame -------------------------------------

class ExameListView(ListaGenericaMixin, ListView):
    model = Exame
    titulo = "Exames"
    icone = "bi-clipboard2-pulse"
    url_prefix = "exame"
    placeholder = "Nome ou nº de utente do paciente..."
    colunas = [("Paciente", "paciente.nome"), ("Tipo", "tipo_exame.nome"),
               ("Equipamento", "equipamento.nome"), ("Data", "data"),
               ("Estado", "get_estado_display")]
    pesquisa = ["paciente__nome", "paciente__num_utente"]
    filtros = [("estado", "Todos os estados", Exame.ESTADO_CHOICES, "estado"),
               ("tipo", "Todos os tipos", TipoExame.objects.all, "tipo_exame_id")]
    select_related = ["paciente", "tipo_exame", "equipamento", "relatorio"]


class ExameDetailView(DetalheGenericoMixin, DetailView):
    model = Exame
    # estende o detalhe genérico e acrescenta o bloco do relatório
    template_name = "exame_detail.html"
    icone = "bi-clipboard2-pulse"
    url_prefix = "exame"
    imagem_campo = "imagem"
    badge_campo = "estado"
    campos = [
        ("Paciente", "paciente.nome", "paciente_detail", "paciente"),
        ("Nº utente", "paciente.num_utente"),
        ("Tipo de exame", "tipo_exame.nome", "tipoexame_detail", "tipo_exame"),
        ("Equipamento", "equipamento", "equipamento_detail", "equipamento"),
        ("Data", "data"),
        ("Observações", "observacoes"),
    ]

    def get_titulo(self, obj):
        return f"{obj.tipo_exame.nome} — {obj.data:%d/%m/%Y}"


class ExameFormMixin(FormularioMixin):
    model = Exame
    form_class = ExameForm
    titulo = "exame"
    icone = "bi-clipboard2-pulse"
    url_prefix = "exame"


class ExameCreateView(ValoresIniciaisGETMixin, ExameFormMixin, CreateView):
    # permite abrir /exames/novo/?paciente=3 com o paciente já escolhido
    parametros_iniciais = ["paciente"]


class ExameUpdateView(ExameFormMixin, UpdateView):
    pass


class ExameDeleteView(ProtegidoDeleteView):
    model = Exame
    url_prefix = "exame"

# --------------------------------- Site público -------------------------------------

class ProfissionalDetalheView(DetailView):
    """Página pública de um profissional (sem cédula, email ou telefone)."""
    model = Medico
    template_name = "publico/profissional_detail.html"
    context_object_name = "medico"


class ServicoDetalheView(DetailView):
    """Página pública de um serviço (tipo de exame)."""
    model = TipoExame
    template_name = "publico/servico_detail.html"
    context_object_name = "servico"


class RegistoView(FormView):
    """Criação de conta de paciente; no fim, a pessoa fica logo autenticada."""
    template_name = "publico/registo.html"
    form_class = RegistoForm
    success_url = reverse_lazy("area_pessoal")

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Conta criada com sucesso. Bem-vindo!")
        return super().form_valid(form)