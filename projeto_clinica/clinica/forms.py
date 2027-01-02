"""
Formulários da aplicação.

  - BootstrapFormMixin: aplica o estilo do Bootstrap a todos os campos.
  - Um ModelForm por entidade, usados na gestão (criar/editar).
  - Formulários do site: login, registo de utente, marcação de exame e perfil do usuário.
"""

from datetime import datetime, time, timedelta
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from .models import Especialidade, Medico, Utente, Relatorio, TipoExame, Equipamento, Exame, so_algarismos

class BootstrapFormMixin:
    """Aplica as classes do Bootstrap a todos os campos do formulário."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                continue
            if isinstance(widget, forms.CheckboxInput):
                css = 'form-check-input'
            elif isinstance(widget, forms.Select):
                css = 'form-select'
            elif isinstance(widget, forms.ClearableFileInput):
                css = 'form-control'
            else:
                css = 'form-control'
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {css}".strip()

class BloquearPKMixin:
    """Ao editar, a chave primária (nº de utente / cédula) fica bloqueada."""
    campo_chave = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.campo_chave and not self.instance._state.adding:
            self.fields[self.campo_chave].disabled = True

class EspecialidadeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Especialidade
        fields = ['nome', 'descricao']
        labels = {
            'nome': 'Nome',
            'descricao': 'Descrição'
        }
        widgets = {
            'descricao': forms.Textarea(attrs={'rows': 3}),
        }


class MedicoForm(BloquearPKMixin, BootstrapFormMixin, forms.ModelForm):
    campo_chave = "n_cedula"
    
    class Meta:
        model = Medico
        fields = ['nome', 'n_cedula', 'especialidade', 'email', 'telefone', 'foto']
        labels = {
            'nome': 'Nome',
            'n_cedula': 'Número de cédula',
            'especialidade': 'Especialidade',
            'email': 'E-mail',
            'telefone': 'Número de telefone',
            'foto': 'Fotografia'
        }


class UtenteForm(BloquearPKMixin, BootstrapFormMixin, forms.ModelForm):
    campo_chave = "n_utente"

    class Meta:
        model = Utente
        fields = ['nome', 'n_utente', 'data_nascimento', 'sexo', 'telefone', 'morada']
        labels = {
            'nome': 'Nome',
            'n_utente': 'Número de utente',
            'data_nascimento': 'Data de nascimento',
            'sexo': 'Sexo',
            'telefone': 'Número de telefone',
            'morada': 'Morada'
        }
        widgets = {
            'data_nascimento': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class MedicoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        especialidade = obj.especialidade.nome if obj.especialidade else 'Sem especialidade'
        return f'{obj.nome} ({especialidade})'


class RelatorioForm(BootstrapFormMixin, forms.ModelForm):
    medico = MedicoChoiceField(
        queryset=Medico.objects.select_related('especialidade').order_by('nome'),
        label='Médico',
    )

    class Meta:
        model = Relatorio
        fields = ['exame', 'medico', 'data', 'observacoes', 'conclusao']
        labels = {
            'exame': 'Exame',
            'medico': 'Médico',
            'data': 'Data',
            'observacoes': 'Observações',
            'conclusao': 'Conclusão',
        }
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'observacoes': forms.Textarea(attrs={'rows': 5}),
            'conclusao': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # só mostrar exames realizados que ainda não têm relatório
        # (ao editar, incluir também o exame deste relatório)
        exames = Exame.objects.filter(relatorio__isnull=True, estado='realizado')
        if self.instance.pk:
            exames = exames | Exame.objects.filter(pk=self.instance.exame_id)
        self.fields['exame'].queryset = exames
        self.fields['medico'].queryset = (
            Medico.objects.select_related('especialidade').order_by('nome')
        )


class TipoExameForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TipoExame
        fields = ['nome', 'especialidade', 'descricao', 'duracao_min', 'preco']
        labels = {
            'nome': 'Nome',
            'especialidade': 'Especialidade',
            'descricao': 'Descrição',
            'duracao_min': 'Duração (min)',
            'preco': 'Preço'
        }
        widgets = {
            'descricao': forms.Textarea(attrs={'rows': 3}),
        }


class EquipamentoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Equipamento
        fields = ['nome', 'fabricante', 'modelo', 'n_serie', 'data_aquisicao',
                  'sala', 'tipos_exame', 'foto']
        labels = {
            'nome': 'Nome',
            'fabricante': 'Fabricante',
            'modelo': 'Modelo',
            'n_serie': 'Nº de série',
            'data_aquisicao': 'Data de aquisição',
            'sala': 'Sala',
            'tipos_exame': 'Tipos de exame suportados',
            'foto': 'Imagem'
        }
        widgets = {
            'data_aquisicao': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'tipos_exame': forms.CheckboxSelectMultiple,
        }


class EquipamentoChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        tipos = ', '.join(t.nome for t in obj.tipos_exame.all())
        if not tipos:
            tipos = 'Sem tipos associados'
        return f'{obj.nome} ({tipos})'


class ExameForm(BootstrapFormMixin, forms.ModelForm):
    equipamento = EquipamentoChoiceField(
        queryset=Equipamento.objects.prefetch_related('tipos_exame').order_by('nome'),
        label='Equipamento',
    )

    class Meta:
        model = Exame
        fields = [
            'utente', 'tipo_exame', 'equipamento', 'data', 'hora', 'estado',
            'observacoes', 'imagem',
        ]
        labels = {
            'utente': 'Utente',
            'tipo_exame': 'Tipo de exame',
            'equipamento': 'Equipamento',
            'data': 'Data',
            'hora': 'Hora',
            'estado': 'Estado',
            'observacoes': 'Observações',
            'imagem': 'Imagem',
        }
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format="%Y-%m-%d"),
            'hora': forms.TimeInput(attrs={'type': 'time'}, format="%H:%M"),
            'observacoes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo_exame'].queryset = (
            TipoExame.objects.select_related('especialidade').order_by('nome')
        )
        self.fields['equipamento'].queryset = (
            Equipamento.objects.prefetch_related('tipos_exame').order_by('nome')
        )

    def clean(self):
        # o equipamento escolhido tem de fazer o tipo de exame escolhido
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo_exame')
        equipamento = cleaned_data.get('equipamento')
        if tipo and equipamento and not equipamento.tipos_exame.filter(pk=tipo.pk).exists():
            self.add_error(
                'equipamento',
                f'O equipamento "{equipamento}" não faz exames do tipo "{tipo}".',
            )
            return cleaned_data

        # o equipamento não pode ter dois exames ao mesmo tempo (os cancelados não contam).
        # Na edição, só se verifica se mudou algo que mexe no horário: assim, acrescentar
        # uma imagem ou observações a um exame antigo nunca é bloqueado.
        data, hora = cleaned_data.get('data'), cleaned_data.get('hora')
        estado = cleaned_data.get('estado')
        utente = cleaned_data.get('utente')
        campos_horario = {'data', 'hora', 'equipamento', 'tipo_exame', 'estado', 'utente'}
        mudou_horario = self.instance.pk is None or campos_horario & set(self.changed_data)
        if mudou_horario and tipo and equipamento and data and hora and estado != 'cancelado':
            if not equipamento.esta_livre(data, hora, tipo.duracao(), ignorar_exame=self.instance):
                self.add_error(
                    'hora',
                    f'O equipamento "{equipamento}" já tem um exame nesse horário.',
                )
            elif utente and not utente.esta_livre(data, hora, tipo.duracao(), ignorar_exame=self.instance):
                self.add_error('hora', f'O utente {utente} já tem outro exame nesse horário.')
        return cleaned_data


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Utilizador ou nº de utente"


# Horário em que a clínica faz exames (usado nas marcações feitas pelo utente).
HORA_ABERTURA = time(8, 0)
HORA_FECHO = time(20, 0)


class MarcacaoForm(BootstrapFormMixin, forms.ModelForm):
    """O utente escolhe o exame, o dia e a hora; o equipamento é escolhido pelo sistema."""
    class Meta:
        model = Exame
        fields = ["tipo_exame", "data", "hora", "observacoes"]
        labels = {
            'tipo_exame': 'Tipo de exame',
            'data': 'Data',
            'hora': 'Hora',
            'observacoes': 'Observações'
        }
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time", "min": "08:00", "max": "20:00"}, format="%H:%M"),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, utente=None, **kwargs):
        # o utente que está a marcar (vem da view), para ver se já tem outro exame à mesma hora
        self.utente = utente
        super().__init__(*args, **kwargs)

    def clean_data(self):
        data = self.cleaned_data["data"]
        if data < timezone.localdate():
            raise forms.ValidationError("Escolha uma data a partir de hoje.")
        return data

    def clean(self):
        cleaned = super().clean()
        tipo = cleaned.get("tipo_exame")
        data = cleaned.get("data")
        hora = cleaned.get("hora")
        if not (tipo and data and hora):
            return cleaned

        equipamentos = list(tipo.equipamentos.all())
        if not equipamentos:
            raise forms.ValidationError("De momento nenhum equipamento da clínica realiza este exame.")

        # o exame tem de começar e acabar dentro do horário da clínica
        duracao = tipo.duracao()
        inicio = datetime.combine(data, hora)
        fim = inicio + timedelta(minutes=duracao)
        if hora < HORA_ABERTURA or fim > datetime.combine(data, HORA_FECHO):
            self.add_error("hora", f"A clínica faz exames entre as {HORA_ABERTURA:%H:%M} e as "
                                   f"{HORA_FECHO:%H:%M}. Este exame demora {duracao} minutos.")
            return cleaned

        # hoje, só a partir da hora atual
        agora = timezone.localtime()
        if data == agora.date() and hora <= agora.time():
            self.add_error("hora", "Essa hora já passou. Escolha uma hora mais tarde.")
            return cleaned

        # o utente não pode ter dois exames ao mesmo tempo
        if self.utente and not self.utente.esta_livre(data, hora, duracao):
            self.add_error("hora", "Já tem outro exame marcado nesse horário.")
            return cleaned

        # escolher o primeiro equipamento que faça o exame e esteja livre nesse horário
        self.equipamento = None
        for equipamento in equipamentos:
            if equipamento.esta_livre(data, hora, duracao):
                self.equipamento = equipamento
                break
        if self.equipamento is None:
            self.add_error("hora", "Esse horário já está ocupado. Escolha outra hora ou outro dia.")
        return cleaned


class RegistoForm(BootstrapFormMixin, forms.Form):
    """
    Registo de utente pelo site público.
    Se já existir um Utente sem conta com esse nº de utente, associa-lhe a nova conta,
    mas só se a data de nascimento coincidir com a que a clínica tem registada.
    """
    nome = forms.CharField(max_length=150)
    n_utente = forms.CharField(label="Nº de utente", max_length=20, validators=[so_algarismos])
    data_nascimento = forms.DateField(
        label="Data de nascimento",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    email = forms.EmailField()
    password1 = forms.CharField(label="Palavra-passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Repetir palavra-passe", widget=forms.PasswordInput)

    utente_existente = None

    # verificar se já há uma conta associada a este nº de utente
    def clean_n_utente(self):
        num = self.cleaned_data["n_utente"]
        if get_user_model().objects.filter(username=str(num)).exists():
            raise forms.ValidationError("Já existe uma conta com este nº de utente.")
        return num

    def clean_data_nascimento(self):
        data = self.cleaned_data["data_nascimento"]
        if data > timezone.localdate():
            raise forms.ValidationError("A data de nascimento não pode ser no futuro.")
        return data

    def clean(self):
        cleaned = super().clean()

        # palavras-passe
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "As palavras-passe não coincidem.")
        elif p1:
            try:
                validate_password(p1)
            except forms.ValidationError as erro:
                self.add_error("password1", erro)

        # associar a utente já existente pelo nº de utente
        num = cleaned.get("n_utente")
        nascimento = cleaned.get("data_nascimento")
        self.utente_existente = None
        if num is not None:
            utente = Utente.objects.filter(n_utente=num).first()
            if utente:
                if utente.user_id:
                    self.add_error("n_utente", "Este nº de utente já tem uma conta.")
                elif nascimento and utente.data_nascimento == nascimento:
                    self.utente_existente = utente
                elif nascimento:
                    # Só o nº de utente não chega: sem esta verificação, quem soubesse o número
                    # de outra pessoa ficava com a conta dela e via os seus exames.
                    # A mensagem não diz qual dos dados está errado, de propósito.
                    raise forms.ValidationError(
                        "Os dados não correspondem aos registados na clínica. "
                        "Confirme o nº de utente e a data de nascimento ou contacte a receção."
                    )
        return cleaned

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        num_str = str(d["n_utente"])
        user = get_user_model().objects.create_user(
            username=num_str,
            email=d["email"],
            password=d["password1"],
            first_name=d["nome"],
        )
        if self.utente_existente:
            utente = self.utente_existente
            utente.user = user
            if not utente.nome:
                utente.nome = d["nome"]
            utente.save()
        else:
            Utente.objects.create(
                nome=d["nome"],
                n_utente=num_str,
                data_nascimento=d["data_nascimento"],
                user=user,
            )
        return user


class PerfilForm(BootstrapFormMixin, forms.ModelForm):
    """O utente edita os seus contactos. Nome e nº de utente só a clínica altera."""
    email = forms.EmailField(required=False)

    class Meta:
        model = Utente
        fields = ["telefone", "morada", "data_nascimento", "sexo"]
        labels = {
            'telefone': 'Nº de telefone',
            'morada': 'Morada',
            'data_nascimento': 'Data de nascimento',
            'sexo': 'Sexo'
        }
        widgets = {
            "data_nascimento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.user_id:
            self.fields["email"].initial = self.instance.user.email
        self.order_fields(["email", "telefone", "morada", "data_nascimento", "sexo"])

    def save(self, commit=True):
        utente = super().save(commit=commit)
        if utente.user_id:
            utente.user.email = self.cleaned_data["email"]
            utente.user.save(update_fields=["email"])
        return utente