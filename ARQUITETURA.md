# Arquitetura do aplicativo local

## Componentes

- **Iniciar.cmd** verifica o Python e inicia o servidor local. A aplicação é individual e não deve ser publicada na rede.
- **index.html** usa HTML, CSS e JavaScript sem etapa de compilação. Permite revisão, filtros, notas, cartas, exportação e importação de arquivo. O conteúdo das vagas é exibido como texto.
- **main.py** expõe a API FastAPI em loopback, verifica Host e Origin, valida o perfil com Pydantic e extrai PDF com pypdf. O agendador opcional executa buscas periódicas. Cada busca consulta no máximo três empresas em paralelo. Um bloqueio evita sobreposição dentro do processo.
- **jobs.py** lê a [Job Board API da Greenhouse](https://docs.greenhouse.io/job-board.html), limpa HTML e normaliza termos. A coleta não envia o currículo. O programa usa apenas leitura pública. O endpoint de candidatura exige credenciais da organização.
- **assist.py** consulta o padrão HTTPS do Windows. A automação usa Playwright para Chrome e Edge ou Selenium em **firefox_agent.py** para Firefox em perfil persistente exclusivo, após confirmação de cada destino. Apenas o domínio job-boards.greenhouse.io é aceito. Uma mudança de endereço interrompe o preenchimento. O módulo não tenta resolver CAPTCHA nem realiza login.
- **submission.py** tenta um único clique após autorização específica no painel. A reserva da vaga é registrada no SQLite. Há verificação de destino, campos, PDF e botão, seguida de busca por uma confirmação visível. Em caso de resultado incerto, uma segunda tentativa automática fica bloqueada. A página pode receber valores assim que forem preenchidos.
- **test_app.py**, **test_submit.py** e **test_firefox.py** cobrem o fluxo com dados sintéticos, respostas simuladas e navegador sem interface. Nenhum formulário de terceiro é enviado.

## Persistência e decisões

SQLite local, versão 2. A tabela documents guarda o PDF e seu hash. screening.py confere os formulários públicos e agrupa respostas por empresa e pergunta. semantic.py usa ONNX Runtime para comparar o perfil e o currículo com os anúncios localmente. O modelo desta instalação é Xenova/paraphrase-multilingual-MiniLM-L12-v2 na revisão 2c4055b12046f11709e9df2c122e59ffbdc2f900. settings armazena perfil, texto do PDF e resultados por fonte. jobs tem chave por origem e ID, URL única, dados do anúncio, presença na fonte, status e notas. events registra as mudanças declaradas pelo usuário. Vagas com URLs diferentes em plataformas distintas podem representar a mesma oportunidade. Verifique antes de se candidatar.

A pontuação soma 50 por correspondência de título e até 50 por competências confirmadas encontradas no texto. O denominador é o menor entre quatro e a quantidade de competências confirmadas, com mínimo um. A nota não mede probabilidade de contratação. Expressões negativas e requisitos obrigatórios precisam de leitura humana. O aplicativo sinaliza incerteza sobre modalidade e local, sem validar elegibilidade. A carta é um modelo determinístico baseado nos campos confirmados, sem serviços de IA ou tradução automática.

## Evolução

Para outras fontes, criar adaptadores independentes que produzam os campos usados por jobs.fetch. Antes de estender o envio a outra plataforma, validar se existe integração autorizada para candidatos, confirmar o destino e o conteúdo, prevenir reenvios e registrar o comprovante. Para uso compartilhado, implementar autenticação, isolamento de dados e perfis por usuário, migrações e controles de privacidade antes de expor o servidor. O aplicativo atual não oferece esses recursos.
