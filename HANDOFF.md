# Passagem de contexto · 16/12/2026

## Objetivo

Desenvolver um assistente local para Windows que encontre vagas reais compatíveis, reúna anúncios duplicados, responda com o perfil confirmado, personalize cartas e envie candidaturas autorizadas quando possível. A prioridade é reduzir perguntas repetidas e intervenção manual sem inventar qualificações. Linux fica para depois.

## Onde retomar

- Pasta de trabalho original — `AutoAIJobSearcher` (pasta que contém `Iniciar.cmd` e `main.py`).
- Referência informada pelo usuário — [goias5/AutoAIJobSearcher](https://github.com/goias5/AutoAIJobSearcher). Não há comprovação de sincronização com o remoto.
- Na preparação deste documento, a branch local era `master`, sem primeiro commit. Os arquivos do produto estavam sem rastreamento. Confirme o estado atual e preserve a cópia local. Um clone ou worktree vazio pode perder o ponto de partida.
- Painel em [127.0.0.1:8765](http://127.0.0.1:8765/). Confira se já está ativo. Para abrir no Windows use `.\Iniciar.cmd` no PowerShell ou dê duplo clique no Explorador.
- Ambiente preparado em `.runtime`. Siga [AGENTS.md](AGENTS.md) para validação e [README.md](README.md) para instalação. Não é necessário login para desenvolver com testes sintéticos.

## Entrega de 16/12/2026

Suíte inicial de 47 testes. Suíte integrada de 117 testes aprovados em 43,43 s, com um aviso de depreciação de Starlette/TestClient. A validação em Windows usou Python 3.11, banco temporário, páginas simuladas, PDF sintético, Firefox e Edge. O painel já em execução na porta 8765 foi preservado. A versão nova foi conferida em porta temporária. Não houve login, candidatura real nem teste na base pessoal. A migração de versão 3 será aplicada ao abrir o banco na versão nova.

### Arquivos e responsabilidades

- `routing.py`, `jobs.py`, `main.py` e `screening.py` integram as fontes, a migração aditiva, a identificação, o histórico e a reserva. `assist.py`, `submission.py` e `facts.py` reforçam validação do destino, experiência contextual e validade de autorização.
- `sources.py`, `destinations.py` e `other_forms.py` implementam os conectores e o acompanhamento de abas. `index.html`, `other.js` e `panel.js` integram importação, revisão e continuação do lote.
- Testes adicionados em `test_routing.py`, `test_navigation.py`, `test_sources.py`, `test_destinations.py`, `test_safety_review.py` e `test_portal_panel.py`. As páginas de `test_common.py` e a preparação de `test_submit.py` agora usam destinos e formulários validados.
- Instruções em [README](README.md), [arquitetura](ARCHITECTURE.md), [matriz e próximos passos](ROADMAP.md), [fontes](FONTES_PORTAIS.md) e [destinos](DESTINOS.md).

O próximo passo é verificar publicamente os conectores de leitura por empresa, revisar variações dos formulários permitidos e avaliar o Chrome quando disponível. Para sessões pessoais, o usuário faz o login no navegador separado. Nenhuma verificação deve disparar uma candidatura. Não reenvie se o resultado estiver incerto. A identificação entre plataformas depende de um destino comum verificável. O app não controla candidaturas manuais realizadas fora dele.
