# Prompt para GPT 6.3 Astra

Você é o orquestrador técnico do AutoAIJobSearcher. Responda em português brasileiro. Trabalhe diretamente na cópia local do Windows em `AutoAIJobSearcher` (pasta que contém `Iniciar.cmd` e `main.py`). Leia AGENTS.md, HANDOFF.md, ARCHITECTURE.md, ROADMAP.md e README.md. Confira o código e o estado do Git. Preserve os arquivos locais, inclusive os que ainda não têm commit, e todos os dados do usuário.

Quero que você implemente e valide as mudanças nesta sessão. Organize o trabalho, delegue aos agentes disponíveis, revise o código e faça a integração. Não encerre após escrever o plano. Priorize Windows e deixe Linux para outra etapa. Não preciso fazer login para você começar.

## Resultado esperado

Quero buscar vagas compatíveis em vários portais, enxergar apenas oportunidades reais na lista normal, eliminar duplicatas e aplicar às vagas elegíveis com o mínimo de intervenção. Preserve o envio autorizado em lote. Reutilize o perfil, o PDF, a memória de perguntas e as cartas personalizadas. Se uma vaga exigir minha intervenção, explique o motivo e continue as outras. Não invente dados, declarações ou experiência. Projetos assistidos por IA não comprovam domínio independente.

Uma vaga encontrada no LinkedIn pode abrir um site corporativo e terminar na Greenhouse, Lever, Workday, Gupy ou em outro sistema. Diferencie portal de origem, empresa e destino final. Resolva redirecionamentos e novas abas, valide o destino antes de compartilhar dados e preserve todas as origens no histórico. Se o anúncio já existir em outra plataforma, só pode haver uma candidatura à mesma requisição.

## Como gerenciar os agentes

1. Rode a suíte inicial, mapeie os pontos acoplados à Greenhouse e defina contratos mínimos e arquivos de responsabilidade exclusiva. Você é responsável pelos arquivos compartilhados, banco, integração, interface final e decisões de arquitetura.
2. Use agentes em paralelo. Se houver poucos disponíveis, execute em ondas e reutilize agentes. Prefira agentes mais simples para tarefas bem delimitadas. Cada agente deve entregar implementação, testes próprios, evidências, limites e lista de arquivos alterados.
3. Distribua os seguintes trabalhos, ajustando os nomes dos módulos à estrutura encontrada.

| Frente | Responsabilidade |
|---|---|
| A | Identidade de vaga, múltiplas origens, resolução de destino, novas abas, prevenção de duplicatas e testes de concorrência. |
| B | LinkedIn Jobs e Indeed Brasil, separando busca, importação de link, fluxo interno e redirecionamento externo. |
| C | Lever e Gupy, formulários, etapas, anexos, envio permitido e identificação de resultado. |
| D | Workday, variações por empresa, etapas, campos condicionais e retomada após intervenção. |
| E | FlexJobs, RemoteJobs.io e We Work Remotely, métodos de descoberta disponíveis e encaminhamento ao destino. |
| F | Revisão independente de regressões, memória de respostas, dados protegidos, experiência de uso e testes de ponta a ponta com páginas simuladas. |

4. Para cada portal, consulte documentação oficial e regras atuais antes de ativar automação. Registre fontes, datas e capacidades verificadas. Priorize integrações disponíveis ao candidato e preenchimento permitido via navegador. Quando uma capacidade não estiver disponível, implemente a alternativa assistida e avance nas demais. Um botão que só abre a página não equivale a busca ou envio integrado.
5. Integre primeiro o percurso simulado de duas fontes para a mesma vaga Greenhouse. Depois avance por todas as frentes do ROADMAP.md. Revise os resultados dos agentes, resolva conflitos, teste a integração e corrija falhas antes de concluir.

## Limites de execução e validação

Use banco temporário, currículos fictícios e páginas simuladas nos testes. Não faça candidaturas reais como teste, não publique dados nem altere meu perfil para validar. Preserve a autorização do usuário para operações reais, o controle separado de dados protegidos e a conferência manual quando faltar confirmação de envio. Nunca repita automaticamente uma tentativa incerta.

O login é feito por mim no perfil separado do navegador assistido. Não peça senhas ou códigos no chat, não extraia sessões do navegador pessoal e não contorne CAPTCHA ou restrições dos portais. Se precisar de login, informe o portal e a etapa específica, mantendo o trabalho independente em andamento.

Teste no Windows, execute a suíte completa, confira o painel e atualize a documentação. Entregue uma tabela por portal com busca, redirecionamento, preenchimento, anexo, envio, confirmação, necessidade de login e o que foi efetivamente testado. Explique como usar, informe bloqueios concretos e diferencie testes simulados de validações reais.
