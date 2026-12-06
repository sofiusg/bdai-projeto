from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, TemplateView, FormView, UpdateView
from .forms import LoginForm, MarcacaoForm, RegistoForm, PerfilForm
from .models import Exame, Medico, TipoExame


# ---------------- Site público ----------------

class InicioView(TemplateView):
    """Página única com as secções Sobre, Profissionais e Serviços."""
    template_name = "publico/inicio.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["medicos"] = Medico.objects.select_related("especialidade")
        context["servicos"] = TipoExame.objects.all()
        return context


class EntrarView(LoginView):
    template_name = "publico/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@login_required
def redirecionar(request):
    """Depois do login: staff vai para a gestão, pacientes para a área pessoal."""
    if request.user.is_staff:
        return redirect("home")
    return redirect("area_pessoal")


# ---------------- Área pessoal ----------------

class PacienteRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Só utilizadores ligados a um paciente."""
    def test_func(self):
        return hasattr(self.request.user, "paciente")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.warning(self.request, "Esta área é só para pacientes.")
            return redirect("inicio")
        return super().handle_no_permission()


class ExamesDoPacienteMixin(PacienteRequiredMixin):
    """Só devolve os exames do próprio paciente (o de outro dá 404)."""
    def get_queryset(self):
        return (Exame.objects.filter(paciente=self.request.user.paciente)
                .select_related("tipo_exame", "equipamento")
                .order_by("-data"))


class AreaPessoalView(ExamesDoPacienteMixin, ListView):
    template_name = "pessoal/area_pessoal.html"
    context_object_name = "exames"


class ExameDetalheView(ExamesDoPacienteMixin, DetailView):
    template_name = "pessoal/exame_detail.html"
    context_object_name = "exame"


class MarcarExameView(PacienteRequiredMixin, CreateView):
    model = Exame
    form_class = MarcacaoForm
    template_name = "pessoal/marcacao.html"
    success_url = reverse_lazy("area_pessoal")

    def form_valid(self, form):
        form.instance.paciente = self.request.user.paciente
        form.instance.equipamento = form.equipamento
        form.instance.estado = "agendado"      # usa o valor real do teu ESTADO_CHOICES
        messages.success(self.request, "Marcação registada com sucesso.")
        return super().form_valid(form)

    def get_initial(self):
        initial = super().get_initial()
        tipo = self.request.GET.get("tipo_exame")
        if tipo:
            initial["tipo_exame"] = tipo
        return initial


class PerfilView(PacienteRequiredMixin, UpdateView):
    """O paciente vê e edita os seus próprios dados."""
    form_class = PerfilForm
    template_name = "pessoal/perfil.html"
    success_url = reverse_lazy("area_perfil")

    def get_object(self, queryset=None):
        return self.request.user.paciente

    def form_valid(self, form):
        messages.success(self.request, "Dados atualizados.")
        return super().form_valid(form)