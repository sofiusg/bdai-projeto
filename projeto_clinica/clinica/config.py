"""
Configuração das entidades.

Consolida a descrição de cada entidade num só dicionário 
(títulos, ícone, endereço url, colunas da lista, campos de pesquisa, filtros, campos do detalhe e relações). 
É lido pelas views genéricas (views.py) e pelo urls.py para gerar as páginas de lista, detalhe, criar, editar e apagar.
"""

from .forms import EquipamentoForm, EspecialidadeForm, ExameForm, MedicoForm, UtenteForm, RelatorioForm, TipoExameForm
from .models import Equipamento, Especialidade, Exame, Medico, Utente, Relatorio, TipoExame

ENTIDADES_CONFIG = {
    "especialidade": {
        "nome_plural": "Especialidades",
        "nome_singular": "especialidade",
        "url_slug": "especialidades",
        "icone": "bi-bookmark-star",
        "model": Especialidade,
        "form_class": EspecialidadeForm,
        "lista": {
            "placeholder": "Pesquisar por nome...",
            "colunas": [
                ("Nome", "nome"),
                ("Descrição", "descricao"),
            ],
            "pesquisa": ["nome"],
        },
        "detalhe": {
            "campos": [
                ("Nome", "nome"),
                ("Descrição", "descricao"),
            ],
            "relacionados": [
                ("Médicos desta especialidade", "medicos", "medico_detail"),
                ("Tipos de exame desta especialidade", "tipos_exame", "tipoexame_detail"),
            ],
        },
    },
    "medico": {
        "nome_plural": "Médicos",
        "nome_singular": "médico",
        "url_slug": "medicos",
        "icone": "bi-person-badge",
        "model": Medico,
        "form_class": MedicoForm,
        "lista": {
            "placeholder": "Nome ou nº de cédula...",
            "colunas": [
                ("Nome", "nome"),
                ("Cédula", "n_cedula"),
                ("Especialidade", "especialidade.nome"),
                ("Email", "email"),
                ("Telefone", "telefone"),
            ],
            "pesquisa": ["nome", "n_cedula"],
            "filtros": [
                (
                    "especialidade",
                    "Todas as especialidades",
                    lambda: Especialidade.objects.all(),
                    "especialidade_id",
                ),
            ],
            "select_related": ["especialidade"],
        },
        "detalhe": {
            "imagem_campo": "foto",
            "campos": [
                ("Nº de cédula", "n_cedula"),
                ("Especialidade", "especialidade.nome", "especialidade_detail", "especialidade"),
                ("Email", "email"),
                ("Telefone", "telefone"),
            ],
            "relacionados": [
                ("Relatórios assinados", "relatorios", "relatorio_detail"),
            ],
        },
    },
    "tipoexame": {
        "nome_plural": "Tipos de exame",
        "nome_singular": "tipo de exame",
        "url_slug": "tipos-exame",
        "icone": "bi-list-check",
        "model": TipoExame,
        "form_class": TipoExameForm,
        "lista": {
            "placeholder": "Nome, descrição ou especialidade...",
            "colunas": [
                ("Nome", "nome"),
                ("Especialidade", "especialidade.nome"),
                ("Descrição", "descricao"),
                ("Duração (min)", "duracao_min"),
                ("Preço", "preco"),
            ],
            "pesquisa": ["nome", "descricao", "especialidade__nome"],
            "filtros": [
                (
                    "especialidade",
                    "Todas as especialidades",
                    lambda: Especialidade.objects.all(),
                    "especialidade_id",
                ),
            ],
            "select_related": ["especialidade"],
        },
        "detalhe": {
            "campos": [
                (
                    "Especialidade responsável",
                    "especialidade.nome",
                    "especialidade_detail",
                    "especialidade",
                ),
                ("Descrição", "descricao"),
                ("Duração (min)", "duracao_min"),
                ("Preço", "preco"),
            ],
            "relacionados": [
                ("Equipamentos que realizam este exame", "equipamentos", "equipamento_detail"),
                ("Exames", "exames", "exame_detail"),
            ],
        },
    },
    "equipamento": {
        "nome_plural": "Equipamentos",
        "nome_singular": "equipamento",
        "url_slug": "equipamentos",
        "icone": "bi-cpu",
        "model": Equipamento,
        "form_class": EquipamentoForm,
        "lista": {
            "placeholder": "Nome, fabricante, modelo ou nº de série...",
            "colunas": [
                ("Nome", "nome"),
                ("Fabricante", "fabricante"),
                ("Modelo", "modelo"),
                ("Nº série", "n_serie"),
                ("Sala", "sala"),
            ],
            "pesquisa": ["nome", "fabricante", "modelo", "n_serie"],
            "filtros": [
                (
                    "tipo",
                    "Todos os tipos de exame",
                    lambda: TipoExame.objects.all(),
                    "tipos_exame",
                ),
            ],
            "prefetch_related": ["tipos_exame"],
        },
        "detalhe": {
            "imagem_campo": "foto",
            "campos": [
                ("Fabricante", "fabricante"),
                ("Modelo", "modelo"),
                ("Nº de série", "n_serie"),
                ("Data de aquisição", "data_aquisicao"),
                ("Sala", "sala"),
            ],
            "relacionados": [
                ("Tipos de exame suportados", "tipos_exame", "tipoexame_detail"),
                ("Exames realizados", "exames", "exame_detail"),
            ],
        },
    },
    "utente": {
        "nome_plural": "Utentes",
        "nome_singular": "utente",
        "url_slug": "utentes",
        "icone": "bi-people",
        "model": Utente,
        "form_class": UtenteForm,
        "lista": {
            "placeholder": "Nome ou nº de utente...",
            "colunas": [
                ("Nome", "nome"),
                ("Nº utente", "n_utente"),
                ("Nascimento", "data_nascimento"),
                ("Sexo", "get_sexo_display"),
                ("Telefone", "telefone"),
            ],
            "pesquisa": ["nome", "n_utente"],
            "filtros": [
                ("sexo", "Todos os sexos", Utente.SEXO_CHOICES, "sexo"),
            ],
        },
        "detalhe": {
            "campos": [
                ("Nº de utente", "n_utente"),
                ("Data de nascimento", "data_nascimento"),
                ("Sexo", "get_sexo_display"),
                ("Telefone", "telefone"),
                ("Morada", "morada"),
            ],
            "relacionados": [
                ("Exames", "exames", "exame_detail"),
            ],
        },
    },
    "exame": {
        "nome_plural": "Exames",
        "nome_singular": "exame",
        "url_slug": "exames",
        "icone": "bi-clipboard2-pulse",
        "model": Exame,
        "form_class": ExameForm,
        "parametros_iniciais": ["utente"],
        "lista": {
            "placeholder": "Nome ou nº de utente...",
            "colunas": [
                ("Utente", "utente.nome"),
                ("Tipo", "tipo_exame.nome"),
                ("Equipamento", "equipamento.nome"),
                ("Data", "data"),
                ("Hora", "hora"),
                ("Estado", "get_estado_display"),
            ],
            "pesquisa": ["utente__nome", "utente__n_utente"],
            "filtros": [
                ("estado", "Todos os estados", Exame.ESTADO_CHOICES, "estado"),
                ("tipo", "Todos os tipos", lambda: TipoExame.objects.all(), "tipo_exame_id"),
            ],
            "select_related": ["utente", "tipo_exame", "equipamento", "relatorio"],
        },
        "detalhe": {
            "imagem_campo": "imagem",
            "badge_campo": "estado",
            "titulo_fn": lambda obj: f"{obj.tipo_exame.nome} ({obj.data:%d/%m/%Y} {obj.hora:%H:%M})",
            "campos": [
                ("Utente", "utente.nome", "utente_detail", "utente"),
                ("Nº utente", "utente.n_utente"),
                ("Tipo de exame", "tipo_exame.nome", "tipoexame_detail", "tipo_exame"),
                ("Equipamento", "equipamento", "equipamento_detail", "equipamento"),
                ("Data", "data"),
                ("Hora", "hora"),
                ("Observações", "observacoes"),
            ],
        },
    },
    "relatorio": {
        "nome_plural": "Relatórios",
        "nome_singular": "relatório",
        "url_slug": "relatorios",
        "icone": "bi-file-earmark-medical",
        "model": Relatorio,
        "form_class": RelatorioForm,
        "parametros_iniciais": ["exame"],
        "lista": {
            "placeholder": "Utente ou conclusão...",
            "colunas": [
                ("Utente", "exame.utente.nome"),
                ("Exame", "exame.tipo_exame.nome"),
                ("Médico", "medico.nome"),
                ("Data", "data"),
                ("Conclusão", "conclusao"),
            ],
            "pesquisa": ["exame__utente__nome", "conclusao"],
            "filtros": [
                ("medico", "Todos os médicos", lambda: Medico.objects.all(), "medico_id"),
            ],
            "select_related": ["medico", "exame__utente", "exame__tipo_exame"],
        },
        "detalhe": {
            "titulo_fn": lambda obj: (
                f"Relatório de {obj.exame.utente.nome} ({obj.data:%d/%m/%Y})"
            ),
            "campos": [
                ("Exame", "exame.tipo_exame.nome", "exame_detail", "exame"),
                ("Utente", "exame.utente.nome", "utente_detail", "exame.utente"),
                ("Médico", "medico.nome", "medico_detail", "medico"),
                ("Data", "data"),
                ("Observações", "observacoes"),
                ("Conclusão", "conclusao"),
            ],
        },
    },
}