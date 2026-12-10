from datetime import date
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from .models import (Especialidade, Medico, Paciente, Relatorio, TipoExame, Equipamento, Exame)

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


class MedicoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Medico
        fields = ['nome', 'num_cedula', 'especialidade', 'email', 'telefone', 'foto']
        labels = {
            'nome': 'Nome',
            'num_cedula': 'Número de cédula',
            'especialidade': 'Especialidade',
            'email': 'E-mail',
            'telefone': 'Número de telefone',
            'foto': 'Fotografia'
        }


class PacienteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Paciente
        fields = ['nome', 'num_utente', 'data_nascimento', 'sexo', 'telefone', 'morada']
        labels = {
            'nome': 'Nome',
            'num_utente': 'Número de utente',
            'data_nascimento': 'Data de nascimento',
            'sexo': 'Sexo',
            'telefone': 'Número de telefone',
            'morada': 'Morada'
        }
        widgets = {
            'data_nascimento': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }


class RelatorioForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Relatorio
        fields = ['exame', 'medico', 'data', 'texto', 'conclusao']
        labels = {
            'exame': 'Exame', 
            'medico': 'Médico', 
            'data': 'Data',
            'texto': 'Observações', 
            'conclusao': 'Conclusão'
        }
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'texto': forms.Textarea(attrs={'rows': 5}),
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


class TipoExameForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TipoExame
        fields = ['nome', 'descricao', 'duracao_min', 'preco']
        labels = {
            'nome': 'Nome',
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
        fields = ['nome', 'fabricante', 'modelo', 'num_serie', 'data_aquisicao',
                  'sala', 'tipos_exame', 'foto']
        widgets = {
            'data_aquisicao': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'tipos_exame': forms.CheckboxSelectMultiple,
        }


class ExameForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Exame
        fields = ['paciente', 'tipo_exame', 'equipamento', 'data', 'estado',
                  'observacoes', 'imagem']
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'observacoes': forms.Textarea(attrs={'rows': 3}),
        }

    def clean(self):
        # o equipamento escolhido tem de fazer o tipo de exame escolhido
        cleaned_data = super().clean()
        tipo = cleaned_data.get('tipo_exame')
        equipamento = cleaned_data.get('equipamento')
        if tipo and equipamento and not equipamento.tipos_exame.filter(pk=tipo.pk).exists():
            self.add_error('equipamento',
                           f'O equipamento "{equipamento}" não faz exames do tipo "{tipo}".')
        return cleaned_data


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Utilizador (nº de utente)"


class MarcacaoForm(BootstrapFormMixin, forms.ModelForm):
    """O paciente escolhe só o exame e o dia; o equipamento é atribuído automaticamente."""
    class Meta:
        model = Exame
        fields = ["tipo_exame", "data", "observacoes"]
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
            self.equipamento = tipo.equipamentos.first()   # related_name da N:N
            if not self.equipamento:
                raise forms.ValidationError("Não há equipamento disponível para este exame.")
        return cleaned


class RegistoForm(BootstrapFormMixin, forms.Form):
    """
    Registo de um novo paciente pelo site. O nº de utente é o nome de utilizador.
    Se já existir um paciente com esse nº de utente e sem conta (criado pela receção),
    a conta liga-se a ele, desde que a data de nascimento coincida.
    """
    nome = forms.CharField(max_length=150)
    num_utente = forms.CharField(max_length=50, label="Nº de utente")
    data_nascimento = forms.DateField(
        label="Data de nascimento",
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    email = forms.EmailField()
    telefone = forms.CharField(max_length=30, required=False)
    password1 = forms.CharField(label="Palavra-passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Repetir palavra-passe", widget=forms.PasswordInput)

    paciente_existente = None

    def clean_num_utente(self):
        num = self.cleaned_data["num_utente"].strip()
        if get_user_model().objects.filter(username=num).exists():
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

        # paciente já registado pela clínica?
        num, nasc = cleaned.get("num_utente"), cleaned.get("data_nascimento")
        self.paciente_existente = None
        if num and nasc:
            paciente = Paciente.objects.filter(num_utente=num).first()
            if paciente:
                if paciente.user_id:
                    self.add_error("num_utente", "Este nº de utente já tem uma conta.")
                elif paciente.data_nascimento != nasc:
                    self.add_error("data_nascimento",
                                   "Os dados não correspondem ao registo existente.")
                else:
                    self.paciente_existente = paciente
        return cleaned

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        user = get_user_model().objects.create_user(
            username=d["num_utente"], email=d["email"],
            password=d["password1"], first_name=d["nome"])
        if self.paciente_existente:
            paciente = self.paciente_existente
            paciente.user = user
            paciente.save()
        else:
            Paciente.objects.create(
                nome=d["nome"], num_utente=d["num_utente"],
                data_nascimento=d["data_nascimento"],
                telefone=d["telefone"], user=user)
        return user


class PerfilForm(BootstrapFormMixin, forms.ModelForm):
    """O paciente edita os seus contactos. Nome e nº de utente só a clínica altera."""
    email = forms.EmailField(required=False)

    class Meta:
        model = Paciente
        fields = ["telefone", "morada", "data_nascimento", "sexo"]
        widgets = {
            "data_nascimento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.user_id:
            self.fields["email"].initial = self.instance.user.email
        self.order_fields(["email", "telefone", "morada", "data_nascimento", "sexo"])

    def save(self, commit=True):
        paciente = super().save(commit=commit)
        if paciente.user_id:
            paciente.user.email = self.cleaned_data["email"]
            paciente.user.save(update_fields=["email"])
        return paciente