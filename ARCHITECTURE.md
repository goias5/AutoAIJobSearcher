# Arquitetura do AutoAIJobSearcher

Este é o mapa para evolução dos conectores. O [documento anterior](ARQUITETURA.md) descreve a base Greenhouse. Abaixo, o fluxo atual e a proposta de extensão estão separados.

## Fluxo atual no Windows

| Responsabilidade | Onde procurar | Comportamento |
|---|---|---|
| Inicialização e painel | `Iniciar.cmd`, `main.py`, `index.html`, `panel.js` | FastAPI local em 127.0.0.1, porta 8765. HTML e JS sem compilação. |
| Coleta | `main.refresh`, `jobs.fetch`, `screening.scan` | Consulta empresas Greenhouse e Lever. Triagem de formulário e lote permanecem exclusivos da Greenhouse. |
| Seleção | `jobs.assess`, `preferences.py`, `roles.py`, `locations.py` | Filtros, afinidade e incertezas de localização, modalidade e requisitos. |
| IA local e cartas | `semantic.py`, `letters.py` | Similaridade local quando disponível e cartas geradas com evidências confirmadas. |
| Respostas | `facts.py`, `profile_answers.py`, `resume_profile.py`, `personal.py`, `screening.py` | Extrai informações do currículo, resolve perguntas e calcula bloqueios. A Central e o perfil usam `responses.js`, `common.js` e `personal.js`. |
| Envio integrado | `main.submit`, `submission.py`, `assist.py`, `firefox_agent.py` | Revalidação do formulário, reserva, preenchimento e tentativa autorizada no destino Greenhouse compatível. |
| Outros sites | `other.js`, `other_forms.py`, rotas `/other/start`, `/other/scan`, `/other/fill` | Identifica a aba e o destino. Orienta etapas ou propõe campos compatíveis na Greenhouse. A pessoa conclui o envio. |

O navegador padrão determina o mecanismo. Firefox usa Selenium. Chrome e Edge usam Playwright. O perfil persistente do assistente é separado do navegador pessoal. A disponibilidade do login depende do site. Hoje o modo genérico acompanha uma aba e uma proposta de preenchimento por vez. A coleta em paralelo não implica controle simultâneo do navegador.

## Persistência e respostas

SQLite local em `private/`. A versão 3 adiciona `origins`, `aliases` e índices por vaga sem excluir registros antigos. `jobs` usa origem e URL únicas. `events` registra estados. `documents` guarda PDF e hash. `settings` inclui perfil, formulários, respostas, definições aprendidas e resultados. A troca do currículo grava o arquivo, o texto extraído e a confirmação pendente em uma transação. Ela invalida a pontuação semântica anterior e preserva o perfil, as respostas e os dados protegidos. Reimportar o mesmo arquivo mantém a confirmação atual. O banco como um todo não é criptografado. Os campos opcionais tratados por `personal.py` usam DPAPI do Windows.

Dados protegidos exibe uma pergunta sobre deficiência ou neurodiversidade. Uma resposta negativa pode servir para perguntas compatíveis só sobre deficiência. Uma resposta afirmativa à pergunta ampla só serve para essa pergunta. Respostas específicas antigas são preservadas enquanto o campo de inclusão é mantido. Perguntas mais específicas sem resposta compatível ficam para revisão e o compartilhamento exige autorização.

A resolução considera dados protegidos, campos manuais e condicionais, respostas específicas, perfil, memória profissional e evidências do currículo. O painel e a revalidação antes do envio usam a mesma resolução. Uma correspondência única de idioma dispensa a confirmação de descrição. A validade depende da pergunta anterior sobre autorização. A memória usa regras de equivalência e normalização. Uma resposta pode estar disponível e ainda exigir preenchimento manual no destino.

`resume_profile.py` usa o texto do PDF local para sugerir contatos, residência, idiomas, formação e links. A primeira importação sugere valores nos campos vazios. Depois de trocar o PDF, a ação **Preencher campos com o PDF salvo** permite aproveitar as novas sugestões nos campos vazios. Perguntas profissionais reconhecidas usam evidências explícitas, com prioridade para as respostas já informadas. Perguntas ambíguas ficam na Central. As regras usam texto selecionável e formatos reconhecidos, com suporte a português e inglês.

## Integração local de 16/12/2026

- `sources.py` reconhece links públicos individuais e prepara a pesquisa manual. `destinations.py` identifica destinos, coleta vagas publicadas na Lever e interpreta etapas no navegador. `jobs.single` usa um host fixo da API Greenhouse, sem fazer requisições a URLs intermediárias fornecidas pelo usuário.
- `POST /other/route` consulta a última navegação assistida. `POST /import-link` recebe `chain` em ordem, `title` e `company` opcionais. A confirmação da origem é humana. Um caminho digitado não comprova relação comercial entre as páginas. O anúncio Greenhouse precisa corresponder ao ID, ao quadro e ao endereço oficial. Destino desconhecido não recebe respostas.
- `routing.save` registra os identificadores sob transação de escrita. Para Greenhouse, o ID interno da vaga ou, na ausência dele, a requisição da empresa pode agrupar publicações. A chave do anúncio continua disponível. Registros anteriores com notas e eventos continuam no banco via aliases. Títulos iguais não unem vagas. A associação usa o quadro da empresa como escopo, sem dedução entre quadros homônimos.
- `routing.blocked` inclui eventos dos registros vinculados. A reserva em `BEGIN IMMEDIATE` precede o executor. Ao iniciar uma instância, reservas interrompidas viram **Conferir envio**. Não execute duas instâncias sobre o mesmo banco. O painel segue para a próxima vaga em caso de erro, sem repetir a anterior.
- Para formulários externos reconhecidos, a orientação mais recente fica em `settings` por ID. O indício de recebimento exige conferência humana. Não há envio automático nesses destinos.

## Referência de desenho inicial

Percurso de referência testado com páginas simuladas.

```text
Anúncio no LinkedIn → link externo → página da empresa → formulário Greenhouse
        ↓                           ↓                         ↓
  preservar origem          validar cada destino       identificar a vaga
        └────────────── vincular ao mesmo registro de candidatura ──────┘
```

### Contratos propostos

| Componente | Entrada | Saída e responsabilidade |
|---|---|---|
| Fonte | Filtros e cursor | Anúncios normalizados, ID externo, URL original, próxima página e diagnóstico. |
| Resolução do destino | Origem e link de candidatura | Caminho validado, domínio final, ID da vaga, plataforma ou motivo para revisão. |
| Formulário | Destino reconhecido | Campos, tipos, opções, dependências, anexos e capacidades disponíveis. |
| Plano | Formulário atual e perfil confirmado | Respostas com origem, pendências, documentos e versão do conteúdo a autorizar. |
| Executor | Plano autorizado e reserva exclusiva | Resultado confirmado, ação manual, falha anterior ao envio ou resultado incerto. |

Mantenha a integração Greenhouse isolada dos demais destinos. Evite generalizar a permissão de domínio do executor atual. Cada destino precisa de validação própria. Se a vaga mudar de endereço ou campos após a autorização, interrompa o envio e reconstrua o plano.

### Identidade e recuperação

- Preserve links de todas as fontes. Use a identificação do destino, organização e ID de requisição para unir anúncios com evidência forte. Títulos parecidos só sugerem revisão. Evite criar dois registros de envio para a mesma vaga.
- Faça migrações aditivas testadas em banco sintético. Mantenha notas, histórico, status e chaves legadas. Uma falha de coleta não deve encerrar anúncios de outra fonte.
- Controle abas por candidatura, inclusive novas janelas. Limite redirecionamentos, detecte ciclos, valide HTTPS e domínio antes de preencher e revalide após navegação. Domínio desconhecido leva ao modo manual.
- Reserve a candidatura em transação antes de enviar. Revalide a autorização, o destino, o documento e as respostas. Diante de interrupção após uma possível submissão, registre **Conferir envio** e bloqueie repetição. Grave apenas evidências mínimas sem dados pessoais.
- O painel deve distinguir origem, destino, compatibilidade, ação necessária e motivo de bloqueio. A busca pode continuar quando outra vaga depende da pessoa.
