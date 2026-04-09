# Local Dev Copilot

## Descrição
O Local Dev Copilot é uma aplicação de assistente de desenvolvimento de software local construída com FastAPI. Ele permite interações via chat com um modelo de linguagem local (Ollama) para auxiliar no desenvolvimento, análise e modificação de projetos de software, sem depender de APIs externas.

## Objetivos Alcançados
- ✅ Servidor FastAPI funcional com endpoints para chat e orquestração
- ✅ Integração com Ollama para modelos de linguagem locais
- ✅ Interface web responsiva para interação via chat
- ✅ Arquitetura modular com separação de responsabilidades (domain, infrastructure, API)
- ✅ Sistema de logging para monitoramento de erros e requisições
- ✅ Análise de contexto de projeto para respostas mais precisas
- ✅ Sessões de chat persistentes com histórico
- ✅ Suporte a múltiplas tarefas (chat, código, análise, etc.)
- ✅ **Engine de execução autônoma com loop de correção**
- ✅ **Parser de intenção para classificação de pedidos**
- ✅ **Planner que gera planos executáveis**
- ✅ **Executor que realiza ações no código**
- ✅ **Validator que verifica resultados e consistência**

## Arquitetura e Organização
O projeto segue uma arquitetura limpa e modular:

### Estrutura de Diretórios
```
local-dev-copilot/
├── main.py                 # Ponto de entrada da aplicação
├── chat.html              # Interface web do chat
├── app/
│   ├── api/               # Endpoints da API
│   │   ├── v1/chat.py     # Endpoints de chat com sessões
│   │   ├── routes_*.py    # Outros endpoints (copilot, orchestrator)
│   ├── domain/            # Lógica de negócio
│   │   ├── models/        # Modelos de dados (Pydantic)
│   │   ├── services/      # Serviços de negócio
│   ├── infrastructure/    # Camada de infraestrutura
│   │   ├── llm/           # Cliente para modelos de linguagem
│   │   ├── logging/       # Sistema de logging
│   │   ├── utils/         # Utilitários
│   ├── config.py          # Configurações
├── static/                # Arquivos estáticos (CSS, JS)
├── sessions/              # Dados de sessões persistidas
├── logs/                  # Logs de execução
└── __pycache__/           # Cache Python
```

### Responsabilidades
- **API Layer**: Gerencia endpoints HTTP, validação de entrada/saída
- **Domain Layer**: Contém lógica de negócio pura, modelos de dados
- **Infrastructure Layer**: Lida com detalhes técnicos (LLM, filesystem, logging)
- **Interface Web**: Fornece UI amigável para interação

## Tecnologias Utilizadas
- **Backend**: Python 3.11+, FastAPI, Pydantic
- **LLM**: Ollama com modelos como Mistral, Qwen2.5-Coder
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Arquitetura**: Domain-Driven Design, Clean Architecture

## Instalação e Configuração

### Pré-requisitos
- Python 3.11+
- Ollama instalado e rodando
- Modelos baixados: `ollama pull mistral`

### Passos de Instalação
1. Clone o repositório
2. Crie ambiente virtual: `python -m venv .venv`
3. Ative o ambiente: `.venv\Scripts\activate` (Windows)
4. Instale dependências: `pip install -r requirements.txt`
5. Inicie Ollama: `ollama serve`
6. Execute a aplicação: `python main.py`

### Configuração
- Endpoint do Ollama: `http://localhost:11434/api/chat` (configurável em `app/config.py`)
- Porta do servidor: 8001 (configurável em `main.py`)

## Uso
1. Acesse `http://localhost:8001` no navegador
2. Crie uma nova sessão de chat
3. Faça perguntas sobre seu projeto ou solicite ajuda com desenvolvimento
4. O assistente terá acesso ao contexto dos arquivos do projeto para respostas precisas

### Endpoints Principais
- `GET /`: Interface web
- `POST /chat/session`: Criar sessão
- `POST /chat/message`: Enviar mensagem
- `POST /copilot/project-chat`: Chat com contexto de projeto
- `POST /copilot/orchestrate`: Orquestração de tarefas

## Desenvolvimento

### Problemas Encontrados e Soluções
Durante o desenvolvimento, foram enfrentados e resolvidos:

1. **Módulo ausente (app.core)**: Criado `app/core/orchestrator/orchestrator.py` com funcionalidade básica
2. **Falta de logging**: Adicionado sistema de logging em todos os endpoints
3. **Ollama não inicializado**: Configurado startup automático e verificação de modelos
4. **Contexto de projeto inadequado**: Implementado `build_project_context` para incluir arquivos relevantes
5. **Respostas em inglês**: Adicionada instrução para responder em português

### Decisões de Design
- **Arquitetura modular**: Facilita manutenção e testes
- **Integração local**: Privacidade e controle total dos dados
- **Sessões persistentes**: Mantém contexto conversacional
- **Logging abrangente**: Ajuda no debugging e monitoramento

## Melhorias Futuras
- 🔄 Suporte a mais modelos LLM
- 🔄 Interface mais rica (React/Vue)
- 🔄 Integração com IDEs (VS Code extension)
- 🔄 Cache de contexto para performance
- 🔄 Suporte a projetos multi-linguagem
- 🔄 Sistema de plugins para extensibilidade
- 🔄 Testes automatizados mais abrangentes
- 🔄 Documentação API com Swagger
- 🔄 Autenticação e autorização
- 🔄 Deploy em containers (Docker)

## Contribuição
Para contribuir:
1. Fork o projeto
2. Crie uma branch para sua feature
3. Faça commits claros
4. Abra um Pull Request

## Licença
Este projeto é open-source. Consulte LICENSE para detalhes.

## Contato
Para dúvidas ou sugestões, abra uma issue no repositório.
