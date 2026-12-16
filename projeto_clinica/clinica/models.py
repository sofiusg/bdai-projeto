"""
Modelo de dados da Clínica de Imagiologia.

Define as entidades e as relações entre elas:
  - Especialidade (1:N com Medico)
  - Medico        (chave primária: nº de cédula)
  - Utente        (chave primária: nº de utente; ligado a um utilizador do Django)
  - TipoExame     (N:N com Equipamento)
  - Equipamento
  - Exame         (pertence a um Utente, a um TipoExame e a um Equipamento)
  - Relatorio     (1:1 com Exame; assinado por um Medico)
"""

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Especialidade(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Medico(models.Model):
    nome = models.CharField(max_length=120)
    n_cedula = models.CharField("Nº de cédula", max_length=20, primary_key=True)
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
    n_utente = models.CharField("Nº de utente", max_length=20, primary_key=True)
    data_nascimento = models.DateField(null=True, blank=True)
    sexo = models.CharField(max_length=1, choices=SEXO_CHOICES, blank=True)
    telefone = models.CharField(max_length=20, blank=True)
    morada = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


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


class Exame(models.Model):
    ESTADO_CHOICES = [
        ('agendado', 'Agendado'),
        ('realizado', 'Realizado'),
        ('cancelado', 'Cancelado'),
    ]

    data = models.DateField()
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='agendado')
    observacoes = models.TextField(blank=True)
    imagem = models.ImageField(upload_to='exames/', blank=True, null=True)
    utente = models.ForeignKey(Utente, on_delete=models.PROTECT, related_name='exames')
    tipo_exame = models.ForeignKey(TipoExame, on_delete=models.PROTECT, related_name='exames')
    equipamento = models.ForeignKey(Equipamento, on_delete=models.PROTECT, related_name='exames')

    class Meta:
        ordering = ['-data']

    def __str__(self):
        return f"{self.tipo_exame} - {self.utente} ({self.data})"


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