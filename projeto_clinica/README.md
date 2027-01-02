# Clínica de Imagiologia

Aplicação web em **Django** com base de dados **PostgreSQL** para gerir uma clínica de imagiologia com as entidades `Especialidade`, `Medico`, `Utente`, `TipoExame`, `Equipamento`, `Exame` e `Relatorio`.

---

## 1. Visão geral

A aplicação está dividida em três componentes:

| Componente | Quem usa | Para que serve | Endereço |
|---|---|---|---|
| **Site público** | Qualquer visitante | Apresentação da clínica, listas de especialidades, serviços e profissionais, criação de conta e login | `/` |
| **Área do utente** | Utente com conta | Ver os seus exames e relatórios, marcar exames (dia e hora), editar o seu perfil | `/area-pessoal/` |
| **Área de staff (gestão)** | Profissionais da clínica | Painel de trabalho e gestão completa de todas as entidades (listar, pesquisar, criar, editar, apagar) | `/gestao/` |

Existe também o **admin do Django** em `/admin/` para administração direta da base de dados.

---

## 2. Estrutura do projeto

```
requirements.txt             bibliotecas necessárias (na pasta acima de projeto_clinica)
projeto_clinica/
├── manage.py
├── dados_exemplo.sql        dados para carregar no pgAdmin
├── media/                   imagens de exemplo (médicos, equipamentos, exames)
├── site_clinica/            configuração do projeto (settings.py, urls.py)
├── clinica/                 a aplicação
│   ├── models.py            entidades e relações
│   ├── forms.py             formulários e validações
│   ├── config.py            descrição de cada entidade para a área de gestão
│   ├── views.py             views do site, área do utente e gestão
│   ├── urls.py              rotas
│   └── migrations/          criação e alterações das tabelas
├── templates/               páginas HTML (base, publico/, pessoal/, staff/)
└── static/css/              estilos CSS
```

---

## 3. Procedimento para correr a aplicação

### Pré-requisitos

- Python
- PostgreSQL e pgAdmin

### Passo 1 - Instalar as dependências necessárias

Na pasta onde está o `requirements.txt`:

```bash
pip install -r requirements.txt
```

Instala o Django 4.2, o `psycopg2-binary` (ligação ao PostgreSQL) e o `Pillow` (imagens).

### Passo 2 - Criar a base de dados no pgAdmin 4

1. Abrir o **pgAdmin 4** e ligar ao servidor PostgreSQL.
2. Criar a base de dados `clinicadb`.
3. Confirmar os dados de ligação em `site_clinica/settings.py`, na secção `DATABASES`. Por omissão, o utilizador é `postgres` e a palavra-passe é `postgres`. Se o PostgreSQL tiver outra palavra-passe, é preciso alterá-la aí.

Os comandos seguintes correm-se dentro da pasta `projeto_clinica` (onde está o `manage.py`).

### Passo 3 - Criar as tabelas

```bash
python manage.py migrate
```

### Passo 4 - Carregar os dados de exemplo

1. No pgAdmin, clicar com o botão direito em **clinicadb → Query Tool**.
2. Executar o ficheiro `dados_exemplo.sql`.

### Passo 5 - Criar o administrador (staff)

```bash
python manage.py createsuperuser
```

Escolher um nome de utilizador (por exemplo, `staff`), um email (pode ficar vazio) e uma palavra-passe. Esta conta dá acesso ao painel de gestão (`/gestao/`) e ao admin (`/admin/`).

### Passo 6 – Arrancar o servidor

```bash
python manage.py runserver
```

Abrir o navegador em **http://127.0.0.1:8000/**.

### Experimentar como utente

Os utentes dos dados de exemplo ainda não têm conta. Para entrar como um deles, usar **Criar conta** no site com o nº de utente e a data de nascimento registados, por exemplo:

| Nº de utente | Nome | Data de nascimento |
|---|---|---|
| 123456789 | Maria Silva | 12/03/1985 |
| 234567890 | José Costa | 25/07/1972 |

A conta fica ligada à ficha existente, com o histórico de exames e relatórios. O nº de utente passa a ser o nome de utilizador para entrar.

---