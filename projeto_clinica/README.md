# Clínica de Imagiologia

Aplicação web em **Django** com base de dados **PostgreSQL** para gerir uma clínica de imagiologia com as entidades `Especialidade`, `Medico`, `Utente`, `TipoExame`, `Equipamento`, `Exame` e `Relatorio`.

---

## 1. Visão geral

A aplicação está dividida em três componentes, cada uma com o seu público:

| Componente | Quem usa | Para que serve | Endereço |
|---|---|---|---|
| **Site público** | Qualquer visitante | Apresentação da clínica, lista de serviços e de profissionais, criação de conta e login | `/` |
| **Área do utente** | Utente com conta | Ver os seus exames e relatórios, marcar exames, editar o seu perfil | `/area-pessoal/` |
| **Área de staff (gestão)** | Profissionais da clínica | Painel de trabalho e gestão completa de todas as entidades (listar, pesquisar, criar, editar, apagar) | `/gestao/` |

Existe também o **admin do Django** em `/admin/` para administração direta da base de dados.

---

## 2. Estrutura do projeto

```
projeto_clinica/
├── manage.py
├── dados_exemplo.sql        dados para carregar no pgAdmin
├── .env.example             modelo das credenciais da base de dados
├── media/                   imagens de exemplo
├── site_clinica/            configuração do projeto (settings, urls)
└── clinica/                 a aplicação
    ├── models.py            entidades e relações
    ├── forms.py             formulários e validações
    ├── config.py            descrição de cada entidade
    ├── views.py             views do site, área do utente e gestão
    ├── urls.py              rotas
    ├── templates/           páginas HTML (base, publico/, pessoal/, staff/)
    └── static/              styles CSS
```

---

## 3. Procedimento para correr a aplicação

### Pré-requisitos

- Python
- PostgreSQL e pgAdmin

### Passo 1 - Instalar as dependências necessárias

### Passo 2 - Criar a base de dados no pgAdmin 4

1. Abrir o **pgAdmin 4** e ligar ao servidor PostgreSQL.
2. Criar a base de dados `clinicadb`.

### Passo 3 - Criar as tabelas

```bash
python manage.py migrate
```

### Passo 4 - Carregar os dados de exemplo (`dados_exemplo.sql`)

1. No pgAdmin, clicar com o botão direito em **clinicadb → Query Tool**.
2. Executar o ficheiro `dados_exemplo.sql`.

### Passo 5 - Criar o administrador (staff)

```bash
python manage.py createsuperuser
```

Escolher um nome de utilizador (por exemplo, `staff`), um email (pode ficar vazio) e uma palavra-passe. Esta conta dá acesso à gestão (`/gestao/`) e ao admin (`/admin/`).

### Passo 7 – Arrancar o servidor

```bash
python manage.py runserver
```

Abrir o navegador em **http://127.0.0.1:8000/**.

---