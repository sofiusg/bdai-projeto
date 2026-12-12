from django.contrib import admin
from .models import Especialidade, Medico, Utente, Relatorio, TipoExame, Equipamento, Exame

admin.site.register(Especialidade)
admin.site.register(Medico)
admin.site.register(Utente)
admin.site.register(Relatorio)
admin.site.register(TipoExame)
admin.site.register(Equipamento)
admin.site.register(Exame)