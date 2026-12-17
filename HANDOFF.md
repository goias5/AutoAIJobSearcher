# Passagem de contexto · 16/12/2026

## Auto-apply no painel · 17/12/2026

`index.html`, `panel.js` e `profile.css` concentram o lote na lista filtrada. Action needed inclui bloqueios e preferências incertas. A prévia exibe exclusões por vaga e separa autorização de dados protegidos. A fila mostra posição, empresa, cargo e resultado. O acompanhamento manual explica status, notas e CAPTCHA. `main.py` revalida o aceite individual de tipo de contrato ausente para o anúncio e filtro atuais. Outras incertezas continuam bloqueando. A busca agendada não envia.

`test_app.py`, `test_portal_panel.py` e `test_screening.py` cobrem os controles, filtro, ordem, interrupção e aceite. Suíte completa com 131 testes aprovados em 59,31 s e um aviso do Starlette/TestClient. SQLite temporário e envios simulados. Sem validação com login ou envio real. A instância na porta 8765 foi preservada. Reinicie após terminar as operações para carregar o servidor atualizado. Veja README e ROADMAP.

## Campo de localização Greenhouse

`profile_answers.py` inclui o campo nativo `location` no plano usando a residência do perfil. `submission.py` e `firefox_agent.py` reconhecem o controle `candidate-location`, conferem a opção selecionada e interrompem o envio quando a correspondência não é única. A pergunta genérica sobre conhecer alguém recebe a resposta negativa automaticamente. `index.html` remove os quatro atalhos por vaga. O endereço do destino continua acessível e o lote continua disponível pelo painel e pelo perfil.

Os 11 testes focados e os 130 da suíte completa passaram. O esquema e o controle foram conferidos no anúncio público. O envio foi validado em páginas simuladas, sem candidatura real nem login.

## Interface em inglês · 17/12/2026

`index.html` e `apresentacao.html` usam inglês nos títulos, menus e diálogos. Os scripts do painel traduzem rótulos de status, perfil, preferências, localidades e revisão. `main.py` e os módulos de integração retornam orientações e erros em inglês. Os valores persistidos e os textos de anúncios e formulários externos mantêm o idioma original. As cartas seguem a preferência do perfil.

A suíte local aprovou 130 testes com um aviso de depreciação do Starlette/TestClient. O Edge conferiu as duas rotas em 360 e 1440 px, incluindo o status exibido em inglês com o valor interno anterior. O Firefox conferiu as preferências. Os testes usaram dados sintéticos. A instância ativa foi preservada. Reinicie o programa para carregar as novas mensagens do servidor. As verificações em portais com login continuam pendentes na [matriz](ROADMAP.md).

## Pendências e respostas automáticas · 17/12/2026

O detalhe deixou de repetir dados do perfil. A carta aparece apenas quando existe campo compatível e conteúdo disponível. As ações por vaga ficam em uma seção recolhida. **Candidatar em lote** abre a autorização das vagas prontas também em Meu perfil, com consentimento explícito para a lista e contagem de confirmações. A busca agendada continua apenas coletando vagas. A API de envio Greenhouse exige credencial da empresa e os termos do MyGreenhouse restringem automação. A verificação do lote usa destinos simulados.

`index.html`, `panel.js` e `responses.js` retiram as notas numéricas dos cartões e do detalhe. O detalhe exibe as pendências para o lote primeiro, com os termos do perfil em uma seção expansível. `profile_answers.py` prioriza a residência compatível do perfil e responde “Não” ou “No” às perguntas reconhecidas sobre conhecer alguém na empresa. Autorizações legais e dados protegidos continuam com tratamento próprio.

`test_profile_answers.py`, `test_responsive.py`, `test_app.py` e `test_portal_panel.py` conferem a resolução de respostas anteriores, a apresentação no Edge e o fluxo de consentimento, com banco temporário. Passaram os 13 testes focados e os 130 da suíte completa, com um aviso de depreciação de Starlette/TestClient. A instância na porta 8765 foi preservada. Reinicie o programa para carregar a regra de respostas. Variações de portais e fluxos com login seguem pendentes na matriz.

## Prática com ferramentas e tecnologias de IA · 17/12/2026

Em `index.html`, a aba Currículo oferece um campo opcional para registrar ferramentas, modelos e plataformas de IA usados diretamente. `main.py` salva o registro no perfil. `resume_profile.py` usa competências confirmadas para a evidência profissional, e a prática com IA fica disponível para consulta local. As anotações anteriores continuam consultáveis e seguem sendo consideradas nas sugestões da primeira importação de PDF. `README.md` descreve o campo e `ROADMAP.md` registra sua capacidade.

`test_app.py` verifica no Edge o salvamento, a reabertura, a consulta das anotações antigas e a geração da carta com competências confirmadas. `test_resume_profile.py` verifica a preservação na troca de PDF, a evidência das respostas e o aviso quando a interface está conectada a uma versão anterior do servidor. A última execução completa durante as alterações simultâneas aprovou 129 de 130 testes. A falha no teste de detalhe da vaga passou na rodada focada seguinte, que aprovou 15 testes com SQLite temporário e dados fictícios. A interface atual em inglês exibe o campo como **Hands-on experience with AI tools and technologies**. A mudança é local e dispensa login. A instância na porta 8765 foi preservada e precisa ser reiniciada para habilitar a edição do campo.

## Substituição de currículo · 17/12/2026

`main.py` mantém dados do perfil, carta fixa, respostas específicas, respostas aprendidas e o registro criptografado quando troca o PDF. O novo arquivo atualiza o texto extraído, invalida a pontuação semântica anterior e pede nova confirmação do perfil. O primeiro PDF completa campos vazios. A reimportação do mesmo arquivo mantém a confirmação. Em `index.html`, a troca preserva as alterações em edição e o botão avisa quando o servidor em execução ainda precisa ser reiniciado.

`test_resume_profile.py` cobre primeira importação com perfil existente, troca pelo painel e pela API, arquivo idêntico e PDF inválido. A validação usa Edge, PDF fictício e SQLite temporário. Os 13 testes focados passaram em 7,11 s. A suíte integrada aprovou 128 testes em 54,01 s, com o aviso de depreciação do Starlette/TestClient. A instância ativa na porta 8765 foi preservada. A correção entra após reiniciar o programa. A troca do PDF é local e dispensa login. As validações em portais permanecem na [matriz](ROADMAP.md).

## Uma pergunta de inclusão · 17/12/2026

`index.html` e `personal.js` exibem uma pergunta de deficiência ou neurodiversidade. O perfil preserva uma resposta específica antiga enquanto a opção atual é mantida. `personal.py` reaproveita uma resposta negativa da pergunta ampla em perguntas compatíveis só sobre deficiência. `responses.js` orienta a concluir no site quando a resposta disponível não cobre o que a empresa pediu. O compartilhamento continua exigindo autorização. `test_personal.py` cobre as combinações e a interface com dados fictícios. A validação com login real permanece pendente.

Os nove testes focados e os 125 testes da suíte integrada passaram. O painel já em execução serve a interface atualizada. A regra de reaproveitamento entra após reiniciar o servidor.

## Currículo e respostas

`resume_profile.py` extrai dados explícitos do PDF em português e inglês. A importação sugere contatos, residência, formação, links e idiomas. Para um currículo já salvo, `index.html` oferece **Preencher campos com o PDF salvo** e pede revisão antes de usar o perfil. O formulário usa os mesmos campos persistidos. A opção preserva os valores já informados.

`common.js` e `responses.js` deixam perguntas novas na Central e mostram no perfil somente os grupos reutilizáveis e as respostas de empresas já guardadas. Em `facts.py` e `profile_answers.py`, a residência completa responde a perguntas geográficas compatíveis e a fluência em inglês atende perguntas reconhecidas sobre comunicação e trabalho em equipe. Evidência explícita permite responder algumas perguntas profissionais e de condução de reuniões. Opções ambíguas e declarações continuam pendentes de revisão. As respostas específicas têm prioridade.

`main.py` e `other_forms.py` usam a resolução na revisão e no preenchimento Greenhouse compatível. `test_resume_profile.py` cobre importação de PDF fictício, ambiguidades, precedência, revalidação antes do envio simulado e aproveitamento de currículo anterior no Edge. A verificação usa SQLite temporário. Os fluxos com login e as variações reais dos formulários seguem pendentes na [matriz](ROADMAP.md). O painel que já estava ativo na porta 8765 foi preservado.

A suíte integrada aprovou 123 testes em 50,50 s. Após o ajuste que mantém visíveis as respostas antigas de duração, os seis testes focados de currículo e interface também passaram. Ambas as execuções apresentaram um aviso de depreciação do Starlette/TestClient.

## Atualização da interface · 16/12/2026

O painel em `/` continua sendo a entrada do programa. `index.html`, `profile.css` e `panel.js` compartilham a nova identidade visual e orientam a primeira busca e a revisão de vagas. “Revisar lote” abre a conferência de todas as vagas prontas, inclusive fora da aba atual. A autorização continua separada. `main.py` inclui o link no rodapé apenas ao servir a nova versão, que oferece `apresentacao.html` em `/apresentacao`. A instância anterior na porta 8765 foi preservada. Reinicie após concluir eventuais operações para ativar a rota.

`test_responsive.py` cobre ida e volta, perfil, sites, abas, filtro e detalhes em Edge com SQLite temporário. Suíte integrada de 119 testes aprovados em 49,73 s, com um aviso de depreciação de Starlette/TestClient. Verificação visual com dados fictícios. Sem login, envio real ou acesso por telefone físico. As pendências de validação dos portais permanecem na [matriz](ROADMAP.md). Uma publicação futura exigirá definir o destino dos botões de abertura fora do ambiente local e manter os dados pessoais e as APIs do painel fora do site público.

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
