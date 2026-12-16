# Destinos de candidatura

Consulta documental em 16/12/2026. A integração identifica anúncios individuais por empresa e identificador da requisição. O acesso da pessoa candidata às etapas varia por empresa.

| Plataforma | Busca e abertura | Preenchimento e anexos | Envio e confirmação | Acesso |
|---|---|---|---|---|
| Lever | API pública de anúncios por empresa, global ou EU. Abre o anúncio hospedado. | Formulário hospedado e currículo manuais. | Envio manual. Conferir comprovante. | Conforme fluxo da empresa. |
| Gupy | Importação de link individual por subdomínio da empresa. Busca no site. | Cadastro, currículo e perguntas no site. Conferir dados importados do PDF. | Envio manual. Conferir inscrição na conta. | Login e verificações no navegador. |
| Workday | Importação de anúncios com identificador de requisição na URL do tenant. Busca no site. | Preenchimento nativo, revisão do currículo e das etapas condicionais no site. | Envio manual. Conferir candidatura na Candidate Home da empresa. | Conforme tenant. Retomar na mesma conta da empresa. |

Lever documenta a consulta pública e o formulário hospedado. A API de candidatura exige credencial da empresa. [Postings API](https://github.com/lever/postings-api)

A documentação Gupy descreve o uso da plataforma pela pessoa candidata e a importação do currículo. [Termos para pessoas candidatas](https://www.gupy.io/termos-de-uso-recrutamento-e-selecao-candidatos) e [processamento do currículo](https://suporte.gupy.io/s/suporte/article/Como-a-Gupy-trata-os-dados-do-curriculo-no-preenchimento-automatico-parser?language=pt_BR)

Workday descreve sites configuráveis, reaproveitamento das informações de candidatura e acompanhamento pela Candidate Home. [Career Sites](https://doc.workday.com/workday-education/en-us/course-manuals/recruiting-for-administrators/career-sites.html) e [Prospects and Candidates](https://doc.workday.com/workday-education/en-us/course-manuals/recruiting-for-administrators/prospects-and-candidates.html)

A inspeção orienta a pessoa pela presença de campos de acesso, campos inválidos, seletor de arquivo ou possível comprovante. Após avançar manualmente, analise a etapa novamente. O reconhecimento de texto de confirmação serve apenas para conferência. Anexos em controles personalizados, etapas em frames e logins em domínios externos podem exigir revisão integral no navegador. Testes sintéticos cobrem identidade, filtragem da resposta Lever e mensagens. As contas reais e o envio em produção dependem de validação individual.
