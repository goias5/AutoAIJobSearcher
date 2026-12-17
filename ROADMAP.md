# Roteiro de desenvolvimento

## Capacidades em 16/12/2026 · Windows

| Portal | Busca | Destino e redirecionamento | Preenchimento | Anexo | Envio | Confirmação | Login | Testes locais |
|---|---|---|---|---|---|---|---|---|
| Greenhouse | API pública por empresa e importação individual | Quadro e ID conferidos com API | Campos compatíveis, respostas do perfil ou currículo confirmado e revisão | PDF e carta | Autorização individual ou lote | Evidência na tela ou conferir | Se solicitado | Formulário, anexos, respostas do currículo, bloqueios, lote, corrida e reinício |
| LinkedIn Jobs | Pesquisa manual com termo e importação | Anúncio interno ou destino externo informado/observado | Manual no portal | Manual | Manual | Manual | Pode exigir | IDs, pesquisa, aba externa e deduplicação |
| Indeed Brasil | Pesquisa manual com termo e importação | Interno ou externo informado/observado | Manual no portal | Manual | Manual | Manual | Pode exigir | IDs, pesquisa e mesma vaga da outra fonte |
| Lever | API pública por empresa e link | Página hospedada e /apply | Orientação por etapa | Manual | Manual | Conferir | Conforme empresa | JSON simulado, filtro, expiração da lista e identificação |
| Gupy | Busca no site e link | Subdomínio e ID | Orientação por etapa | Manual | Manual | Conferir | Geralmente na inscrição | URLs e regras compartilhadas de etapa |
| Workday | Link individual | Empresa e requisição em URLs compatíveis | Orientação por etapa | Manual | Manual | Conferir | Conforme empresa | URLs, seis telas simuladas e persistência de orientação |
| FlexJobs | Indisponível | Identificação local apenas | — | — | — | — | Não testado | Formato de link e bloqueio |
| RemoteJobs.io | Indisponível | Identificação local apenas | — | — | — | — | Não testado | Formato de link e bloqueio |
| We Work Remotely | Indisponível | Identificação local apenas | — | — | — | — | Não testado | Formato de link e bloqueio |

A [Job Board API](https://docs.greenhouse.io/job-board.html) documenta leitura pública e credencial da organização para o POST. O app mantém o envio pelo navegador somente com autorização e onde permitido. A consulta pública não concede permissão geral de automação. Consulte [fontes e restrições de idade](FONTES_PORTAIS.md) e [regras dos destinos](DESTINOS.md). Consulta documental em 16/12/2026.

## Interface local

| Tela | Capacidade atual | Validação | Limite |
|---|---|---|---|
| Idioma da interface | Painel em `/` e apresentação em `/apresentacao` em inglês, com rótulos de status independentes dos valores salvos | Edge em 360 e 1440 px. Testes locais de perfil, status, filtros e perguntas em português e inglês | Anúncios, perguntas e respostas de portais mantêm o idioma de origem. Cartas seguem a preferência do perfil |
| Minhas vagas em `/` | Abas, filtro, orientação inicial, perfil e revisão de lote. Pendências no início do detalhe e correspondências do perfil sem notas numéricas | Edge com 360 e 1440 px, base vazia e vaga simulada | Sem acesso remoto |
| Respostas automáticas Greenhouse | Residência do perfil no campo nativo, inclusive no seletor de localização, e resposta negativa para perguntas reconhecidas sobre conhecer alguém na empresa | Plano simulado em português e inglês, visualização no Edge e seletor simulado | O navegador só seleciona uma localização correspondente e única. Confirmação em formulários reais continua pendente |
| Candidaturas em lote | Auto-apply no painel segue a aba, a busca e a ordem visíveis. Mostra exclusões, aceite individual de contrato não informado, prévia autorizada, vaga em andamento e total confirmado. Carta visível no detalhe quando há campo compatível e conteúdo | Edge com filtro, fila vazia, interrupção, erro e resultado incerto simulados. API com troca de preferência | A busca agendada apenas coleta. Envio condicionado à autorização do lote e à permissão no destino |
| Currículo e Central de respostas | Troca do PDF com preservação do perfil e das respostas. Sugestões de formação, links, residência, contato e idiomas | Primeira importação e troca com PDF fictício, SQLite temporário e Edge. Reutilização de respostas compatíveis em português e inglês com formulário simulado | Formatos reconhecidos no texto do PDF. Novo arquivo requer confirmação do perfil. Opções ambíguas e perguntas sem evidência ficam para revisão |
| Prática com ferramentas e tecnologias de IA | Registro opcional de ferramentas, modelos e plataformas usados diretamente. Consulta às anotações anteriores | Salvamento, reabertura e carta automática no Edge com SQLite temporário. Preservação na troca do PDF sintético | Registro local do perfil |
| Dados protegidos | CPF, nacionalidade e inclusão permanecem salvos na troca do PDF. Uma pergunta sobre deficiência ou neurodiversidade, com reaproveitamento em perguntas compatíveis | Edge, SQLite temporário e formulários simulados | Perguntas mais específicas ficam para revisão quando a resposta salva não se aplica |
| Apresentação em `/apresentacao` | Prévia fictícia, etapas, dúvidas frequentes e retorno ao painel | Navegação local nas duas larguras | Sem publicação ou instalador web |

## Validações ainda necessárias

- LinkedIn e Indeed exigem verificar, quando permitido e com conta elegível, o fluxo interno e a passagem ao site da empresa. Não há coleta automática no portal. O link sozinho não identifica se a candidatura é interna.
- Greenhouse e Lever precisam de verificação pública com empresas escolhidas. A cobertura de perguntas e confirmações depende de cada formulário.
- Na Gupy e no Workday falta validar com sessão própria a retomada e os layouts de cada empresa. A orientação depende de URL reconhecida e controles visíveis. O preenchimento, o anexo e o envio continuam manuais, inclusive na Lever.
- Firefox observa URLs entre operações e uma única aba nova. Edge acompanha eventos da aba e popups. Etapas intermediárias podem não aparecer. O limite é de 12 endereços. Confirme o percurso antes de importar. Chrome não estava instalado nos caminhos padrão.
- FlexJobs, RemoteJobs.io e We Work Remotely permanecem indisponíveis por restrições etárias. Não foram testados com conta.

## Acompanhamento do roteiro original

### 1. Base compartilhada

- [x] Registrar resultados iniciais da suíte, identificar dependências Greenhouse em coleta, triagem, interface e envio.
- [x] Definir interfaces de fontes e destinos e capacidades por portal. Integrar Greenhouse como referência sem quebrar dados atuais.
- [x] Implementar vínculo de múltiplas origens, deduplicação persistente e reserva única. Testar migração, reinício e concorrência.
- [ ] Resolver links internos, externos, cadeias e novas abas. Suspender apenas a vaga afetada por login, verificação ou destino desconhecido.

**Primeiro marco** — dois anúncios simulados de origens diferentes apontam para a mesma vaga Greenhouse. O painel preserva as duas origens e só permite uma tentativa autorizada, mesmo após reiniciar.

### 2. Integrações prioritárias

- [x] LinkedIn e Indeed como fontes. Separar descoberta autorizada, importação de links, candidatura interna e encaminhamento externo.
- [ ] Lever, Gupy e Workday como destinos. Separar por plataforma a leitura, inspeção, preenchimento, anexos, etapas e confirmação.
- [x] Verificar a documentação oficial e as condições aplicáveis a candidatos. Registrar links, data, requisitos de conta e limitações. Se uma funcionalidade depender de acesso indisponível, entregar as partes possíveis e indicar a alternativa assistida.
- [x] Mostrar capacidades reais e bloqueios no painel. Usar a Central de respostas e a memória entre empresas sem duplicar o perfil.

### 3. Ampliar cobertura e validar

- [ ] Avaliar e implementar as capacidades possíveis de FlexJobs, RemoteJobs.io e We Work Remotely com o mesmo contrato.
- [ ] Verificar sessões expiradas, campos alterados, anexos obrigatórios, múltiplas páginas, declarações, erros de rede, autorização expirada, anúncios encerrados e resultado incerto.
- [ ] Testar no Windows com Firefox e, onde disponíveis, Edge e Chrome. Separar testes sintéticos, verificações públicas de leitura e validações que exigem login.
- [x] Atualizar instruções de uso e esta matriz. Documentar o passo exato que falta por portal, sem declarar integração completa com base em um atalho.

## Critérios de conclusão por portal

Cada entrega identifica a fonte e o destino, documenta o método permitido, testa as capacidades implementadas e oferece uma saída manual clara para as demais. A interface precisa distinguir vaga encontrada, pronta, bloqueada, enviada e aguardando conferência. Nenhum teste pode disparar um envio externo. Uma candidatura real é uma operação separada do desenvolvimento.
