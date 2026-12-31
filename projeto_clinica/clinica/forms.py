"""
Formulários da aplicação.

  - BootstrapFormMixin: aplica o estilo do Bootstrap a todos os campos.
  - Um ModelForm por entidade, usados na gestão (criar/editar).
  - Formulários do site: login, registo de utente, marcação de exame e perfil do usuário.
"""

from datetime import date
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from .models import Especialidade, Medico, Utente, Relatorio, TipoExame, Equipamento, Exame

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
            'utente', 'tipo_exame', 'equipamento', 'data', 'estado',
            'observacoes', 'imagem',
        ]
        labels = {
            'utente': 'Utente',
            'tipo_exame': 'Tipo de exame',
            'equipamento': 'Equipamento',
            'data': 'Data',
            'estado': 'Estado',
            'observacoes': 'Observações',
            'imagem': 'Imagem',
        }
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format="%Y-%m-%d"),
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


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Utilizador ou nº de utente"


class MarcacaoForm(BootstrapFormMixin, forms.ModelForm):
    """O utente escolhe só o exame e o dia."""
    class Meta:
        model = Exame
        fields = ["tipo_exame", "data", "observacoes"]
        labels = {
            'tipo_exame': 'Tipo de exame',
            'data': 'Data',
            'observacoes': 'Observações'
        }
        widgets = {
            "data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_data(self):
        data = self.cleaned_data["data"]
        if data < date.today():
            raise forms.ValidationError("Escolha uma data a partir de hoje.")
        return data

    def clean(self):
        cleaned = super().clean()
        tipo = cleaned.get("tipo_exame")
        if tipo:
            self.equipamento = tipo.equipamentos.first()
            if not self.equipamento:
                raise forms.ValidationError("Não há equipamento disponível para este exame.")
        return cleaned


class RegistoForm(BootstrapFormMixin, forms.Form):
    """
    Registo de utente pelo site público.
    Se já existir um Utente sem conta com esse nº de utente, associa-lhe a nova conta.
    """
    nome = forms.CharField(max_length=150)
    n_utente = forms.IntegerField(label="Nº de utente", min_value=1)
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
        self.utente_existente = None
        if num is not None:
            utente = Utente.objects.filter(n_utente=num).first()
            if utente:
                if utente.user_id:
                    self.add_error("n_utente", "Este nº de utente já tem uma conta.")
                else:
                    self.utente_existente = utente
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