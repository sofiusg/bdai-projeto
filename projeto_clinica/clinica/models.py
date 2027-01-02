"""
Modelo de dados da Clínica de Imagiologia.

Define as entidades e as relações entre elas:
  - Especialidade (1:N com Medico e 1:N com TipoExame)
  - Medico        (chave primária: nº de cédula)
  - Utente        (chave primária: nº de utente; ligado a um utilizador do Django)
  - TipoExame     (N:N com Equipamento)
  - Equipamento
  - Exame         (pertence a um Utente, a um TipoExame e a um Equipamento; tem dia e hora)
  - Relatorio     (1:1 com Exame; assinado por um Medico)
"""

from datetime import datetime, timedelta

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator


# Os números de cédula e de utente entram nos endereços das páginas (/gestao/utente/123/).
# Só algarismos: um "/" no número partia o endereço e dava erro.
so_algarismos = RegexValidator(r"\A[0-9]+\Z", "Use apenas algarismos.")

# Duração usada quando um tipo de exame não tem a duração preenchida.
DURACAO_PADRAO_MIN = 30


def horario_livre(exames, data, hora, duracao_min, ignorar_exame=None):
    """
    Diz se nenhum dos `exames` ocupa o intervalo de `hora` até `hora` + `duracao_min` no dia `data`.
    Serve para o equipamento (não pode fazer dois exames ao mesmo tempo) e para o utente
    (não pode estar em dois exames ao mesmo tempo). Exames cancelados não contam.
    `ignorar_exame` serve para a edição: um exame não pode chocar consigo próprio.
    """
    inicio = datetime.combine(data, hora)
    fim = inicio + timedelta(minutes=duracao_min)

    # exames desse dia (SELECT ... WHERE data = ... AND estado <> 'cancelado')
    outros = exames.filter(data=data).exclude(estado="cancelado").select_related("tipo_exame")
    if ignorar_exame is not None and ignorar_exame.pk:
        outros = outros.exclude(pk=ignorar_exame.pk)

    for outro in outros:
        outro_inicio = datetime.combine(outro.data, outro.hora)
        outro_fim = outro_inicio + timedelta(minutes=outro.tipo_exame.duracao())
        # dois intervalos chocam se cada um começa antes de o outro acabar
        if inicio < outro_fim and outro_inicio < fim:
            return False
    return True


class Especialidade(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Medico(models.Model):
    nome = models.CharField(max_length=120)
    n_cedula = models.CharField("Nº de cédula", max_length=20, primary_key=True,
                                validators=[so_algarismos])
    email = models.EmailField(blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    foto = models.ImageField(upload_to='medicos/', blank=True, null=True)
    especialidade = models.ForeignKey(Especialidade, on_delete=models.PROTECT, related_name='medicos')

    class Meta:
        ordering = ['nome']
        verbose_name = 'médico'
        verbose_name_plural = 'médicos'

    def __str__(self):
        return self.nome


class Utente(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="utente")

    SEXO_CHOICES = [('F', 'Feminino'), ('M', 'Masculino'), ('O', 'Outro')]

    nome = models.CharField(max_length=120)
    n_utente = models.CharField("Nº de utente", max_length=20, primary_key=True,
                                validators=[so_algarismos])
    data_nascimento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=1, choices=SEXO_CHOICES, blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    morada = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome

    def esta_livre(self, data, hora, duracao_min, ignorar_exame=None):
        """O utente não tem outro exame nesse dia e intervalo."""
        return horario_livre(self.exames, data, hora, duracao_min, ignorar_exame)


class TipoExame(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    duracao_min = models.PositiveIntegerField(null=True, blank=True)
    preco = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    # Especialidade: só médicos desta especialidade assinam os relatórios
    especialidade = models.ForeignKey(
        Especialidade, verbose_name="Especialidade",
        on_delete=models.PROTECT, related_name='tipos_exame')

    class Meta:
        ordering = ['nome']
        verbose_name = 'tipo de exame'
        verbose_name_plural = 'tipos de exame'

    def __str__(self):
        return self.nome

    def duracao(self):
        """Duração em minutos (com um valor por omissão se não estiver preenchida)."""
        return self.duracao_min or DURACAO_PADRAO_MIN


class Equipamento(models.Model):
    nome = models.CharField(max_length=120)
    fabricante = models.CharField(max_length=100, blank=True)
    modelo = models.CharField(max_length=100, blank=True)
    n_serie = models.CharField(max_length=50, unique=True)
    data_aquisicao = models.DateField(null=True, blank=True)
    sala = models.CharField(max_length=50, blank=True)
    foto = models.ImageField(upload_to='equipamentos/', blank=True, null=True)
    tipos_exame = models.ManyToManyField(TipoExame, related_name='equipamentos', blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return f"{self.nome}"

    def esta_livre(self, data, hora, duracao_min, ignorar_exame=None):
        """O equipamento não tem outro exame nesse dia e intervalo."""
        return horario_livre(self.exames, data, hora, duracao_min, ignorar_exame)


class Exame(models.Model):
    ESTADO_CHOICES = [
        ('agendado', 'Agendado'),
        ('realizado', 'Realizado'),
        ('cancelado', 'Cancelado'),
    ]

    data = models.DateField()
    hora = models.TimeField()
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='agendado')
    observacoes = models.TextField(blank=True)
    imagem = models.ImageField(upload_to='exames/', blank=True, null=True)
    utente = models.ForeignKey(Utente, on_delete=models.PROTECT, related_name='exames')
    tipo_exame = models.ForeignKey(TipoExame, on_delete=models.PROTECT, related_name='exames')
    equipamento = models.ForeignKey(Equipamento, on_delete=models.PROTECT, related_name='exames')

    class Meta:
        ordering = ['-data', '-hora']

    def __str__(self):
        quando = f"{self.data:%d/%m/%Y}" if self.data else ""
        if self.hora:
            quando += f" {self.hora:%H:%M}"
        return f"{self.tipo_exame} - {self.utente} ({quando})"


class Relatorio(models.Model):
    data = models.DateField()
    observacoes = models.TextField("Observações", blank=True)
    conclusao = models.CharField("Conclusão", max_length=500)
    medico = models.ForeignKey(Medico, on_delete=models.PROTECT, related_name='relatorios')
    exame = models.OneToOneField(Exame, on_delete=models.PROTECT, related_name='relatorio')

    class Meta:
        ordering = ['-data']
        verbose_name = 'relatório'
        verbose_name_plural = 'relatórios'

    def clean(self):
        """O relatório só pode ser assinado por um médico da especialidade responsável."""
        super().clean()
        if self.exame_id and self.medico_id:
            especialidade = self.exame.tipo_exame.especialidade
            if self.medico.especialidade_id != especialidade.pk:
                raise ValidationError({
                    "medico": f"Este exame só pode ser reportado por médicos de {especialidade}."
                })

    def __str__(self):
        return f"Relatório de {self.exame}"