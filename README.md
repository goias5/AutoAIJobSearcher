# AutoAIJobSearcher · Windows

Abra **Iniciar.cmd** com dois cliques. O painel usa http://127.0.0.1:8765 no navegador padrão. Mantenha a janela de terminal aberta, use Ctrl+C para parar. Uma instância por vez.

O painel **Minhas vagas** abre diretamente. No rodapé, **Conheça o assistente** leva à [página de apresentação local](http://127.0.0.1:8765/apresentacao), com exemplos fictícios. Se o programa já estava aberto durante a atualização, termine as operações em andamento e reinicie pelo Iniciar.cmd para carregar a nova rota. As telas se adaptam à largura da janela. O acesso continua restrito ao computador Windows que executa o programa.

## Perfil e candidaturas

1. Em **Meu perfil → Currículo**, confira o PDF salvo ou envie outro. A primeira importação sugere valores nos campos vazios. Trocar o PDF preserva o perfil, as respostas, os dados protegidos e a apresentação. Use **Preencher campos com o PDF salvo** para aproveitar novas sugestões nos campos vazios. Confira o PDF e os campos que deseja atualizar. Marque a confirmação e salve o perfil antes de se candidatar.
2. Os filtros de título, exclusão, localização e modalidade determinam a busca. Os demais campos são referências para revisão. O app não deduz autorização de trabalho, salário, idade nem elegibilidade. Confira essas condições por vaga.
3. Atualizar vagas confere formulários públicos da Greenhouse e anúncios publicados pela Lever. A aba Abertas filtra por anúncios verificados nas últimas 24 horas e remove bancos de talentos reconhecidos no título. O histórico preserva registros acompanhados. A disponibilidade pode mudar após a busca.
4. Abra uma vaga e resolva as pendências mostradas no início do detalhe. A Central de respostas reúne perguntas de várias empresas. A residência vem do perfil quando o campo é compatível. Perguntas reconhecidas sobre conhecer alguém na empresa recebem “Não” ou “No” em formulários compatíveis. Se você conhece alguém e quer mencionar o contato, abra a candidatura e preencha pelo site. Os campos protegidos têm autorização separada.
5. Abra **Revisar lote** no painel ou **Candidatar em lote** no perfil. A lista inclui todas as vagas prontas, independentemente da aba ou busca de texto. Confirme o envio para essa lista. Mantenha o painel aberto enquanto o app revalida e envia uma candidatura por vez. É possível parar após a atual. O resultado mostra cada tentativa e o total confirmado. As cartas são geradas a partir do perfil e da vaga quando o formulário aceita uma e o perfil está no modo automático.
6. A lista usa correspondências de título e competências para ordenar as vagas. Quando disponível, a IA local também compara o currículo com as descrições para ajudar na ordenação. O detalhe mostra os termos encontrados em vez de uma nota.

## Responder uma vez

Em **Meu perfil → Respostas**, revise preferências e informações que valem para várias empresas. Perguntas novas aparecem na **Central de respostas** e nos detalhes da vaga. As respostas reutilizáveis já guardadas ficam em **Respostas de empresas já salvas**. A Central permite filtrar por duração e por perguntas com várias opções. As pendências também indicam campos que precisam ser preenchidos no site.

Em **Meu perfil → Currículo → CPF, nacionalidade e inclusão**, os campos são opcionais. Esses valores são protegidos pela conta Windows via DPAPI. Para usá-los em candidaturas integradas, autorize o compartilhamento no envio. O app não deduz a nacionalidade a partir da localização.

### Buscar e vincular anúncios

1. Em **Meu perfil**, informe os códigos públicos das empresas nos campos Greenhouse e Lever. Separe por vírgulas. Para a região europeia da Lever use o prefixo `eu:`. Há um limite de 12 códigos por conector. Salve e clique em **Atualizar vagas**. A busca agendada consulta essas mesmas empresas sem enviar.
2. Em **Sites de vagas**, use a pesquisa assistida do LinkedIn ou Indeed, ou abra a Gupy. A pessoa navega e decide onde se candidatar. A consulta por palavra-chave abre os resultados no portal. Não há extração deles.
3. Para gravar um anúncio, cole o link público individual. Para uma candidatura externa, inclua na linha seguinte o destino final. Também é possível usar **Usar percurso da aba**. Confira se todos os links representam a mesma vaga. Remova etapas de login e endereços alheios. No Firefox, se a página de origem não aparecer, cole o link dela antes do destino. Clique em **Importar e conferir**.
4. A Greenhouse precisa confirmar a vaga e o formulário. Anúncios verificados pela API da Lever também podem aparecer em **Abertas**. Os demais links reconhecidos entram em **Salvas** para conferência. Quando o destino de um anúncio salvo ficar conhecido, importe o par de links para vincular o histórico. O painel permite filtrar por origem ou destino. Confira as notas anteriores ao unir anúncios.
5. Para Lever, Gupy e Workday, use **Continuar na aba assistida** e **Analisar campos** a cada etapa compatível. Confira e preencha no site. A última orientação fica na vaga reconhecida. Se houver possível comprovante, confira a conta e registre o resultado. Reabrir a página pode exigir retomar o processo pelo próprio portal. O assistente não guarda senhas nem respostas do formulário externo para reconstruir a sessão.
6. Em formulário Greenhouse reconhecido e permitido, **Analisar campos** propõe respostas comuns vazias. Confira o domínio e marque as respostas que deseja compartilhar. Uma mudança de aba ou página exige nova análise. O envio em lote permanece exclusivo das vagas Greenhouse elegíveis.

Consulte a [matriz e os limites](ROADMAP.md), as [regras das fontes](FONTES_PORTAIS.md) e a [documentação dos destinos](DESTINOS.md). O painel já aberto precisa ser reiniciado para carregar mudanças no servidor. Depois de concluir as operações em curso, use Ctrl+C no terminal do programa e abra **Iniciar.cmd** novamente.

### Autorização, idiomas e perguntas novas

Em **Meu perfil → Respostas**, informe a autorização para morar e trabalhar no seu país de residência. Se escolher Sim, indique N/A se não for estrangeiro, Permanente ou Até uma data. A pergunta de validade é vinculada à autorização anterior. Uma data vencida impede o reaproveitamento. As perguntas específicas sobre o Brasil são independentes.

Em **Disponibilidade**, um nível fluente ou nativo atende perguntas reconhecidas sobre conversar em inglês ou trabalhar em equipes que usam inglês. Conduzir reuniões internacionais pode usar um relato explícito de prática no currículo junto com a fluência confirmada. Perguntas específicas e opções ambíguas ficam para revisão na Central.

O app usa evidências explícitas do currículo confirmado para perguntas reconhecidas de prática profissional e de proficiência. Em perguntas que juntam as duas, ele procura evidência de prática e um nível declarado que corresponda a uma única opção. A Central mostra a origem da resposta e preserva o texto e as opções da empresa. Quando precisar responder, a primeira resposta compatível pode ser reutilizada em perguntas equivalentes. Apague o valor em Respostas e salve para suspender o uso geral. Respostas específicas já salvas têm prioridade.

## Perguntas já respondidas

Em **Meu perfil → Currículo**, informe a residência como cidade, estado e país para responder a perguntas equivalentes de localização. A residência é independente das preferências de localização. O app usa o perfil confirmado para perguntas equivalentes de contato, formação, links, idiomas, início e pretensão salarial quando o formato permitir. Salário atual, cidadania, tempo de experiência e outras declarações dependem de respostas explícitas.

O botão de cada vaga mostra apenas as perguntas dela. Em Já respondidas, uma alteração salva vale para aquela empresa e pergunta. Remover a resposta específica restaura o uso do perfil. Declarações pessoais exigem confirmação. Caso o formulário externo não aceite uma resposta preparada, a candidatura fica para revisão.

## Emprego, experiência e declarações

No painel da vaga, expanda as pendências, responda diretamente nos campos e clique em Salvar respostas da vaga antes de navegar. A tela Central de respostas reúne perguntas de várias empresas. Uma resposta específica salva substitui o perfil para aquela pergunta. Para voltar ao perfil, retire a resposta em Já respondidas.

Em Meu perfil → Emprego, informe a situação profissional, empresa, salário base atual em reais e remuneração variável, se desejar. O salário base atual só é reaproveitado automaticamente a partir desse campo se a caixa de compartilhamento estiver marcada. Respostas digitadas diretamente nas perguntas têm prioridade. A pretensão salarial fica em Salário.

Na seção de currículo do perfil, use o campo opcional de prática com ferramentas e tecnologias de IA para registrar ferramentas, modelos ou plataformas que você usou diretamente. O campo é uma anotação local do perfil. A pontuação e as cartas usam a lista de competências confirmadas. Se você preencheu o campo anterior, suas anotações estão disponíveis para consulta abaixo do novo campo.

A pergunta sobre anos de backend com Node.js e TypeScript tem um valor próprio. A detecção de incompatibilidade é limitada a requisitos explícitos reconhecidos, por isso confira a descrição antes de enviar.

Para a pergunta sobre a descoberta de uma vaga pública, a busca com IA pode sugerir Other ou Outro. Perguntas sobre conhecer a empresa, indicações e declarações pessoais são distintas. Nenhuma declaração de conflito da Wellhub é presumida. As escolhas e detalhes são guardados localmente por vaga. A opção de não ter nada a declarar exclui as demais e torna os detalhes não aplicáveis. Confira e conclua a declaração no site.

## Faixas e modalidades

Escolha uma faixa para cada moeda em Meu perfil. Os valores são mensais e inteiros. Para informar um valor exato, use a faixa personalizada com dois limites iguais. “Ainda não informado” deixa o campo em aberto. “Sem pretensão definida” e “A combinar” registram preferências distintas. Nenhuma delas é convertida em zero ou em uma resposta automática.

Marque uma ou mais modalidades. O botão Aceitar todas marca Remoto, Híbrido e Presencial. Se desmarcar todas, escolha uma antes de salvar. O filtro usa indícios explícitos de modalidade no título e na localização. Havendo restrição, anúncios com modalidade incerta continuam visíveis para revisão e ficam fora do lote. Separe as expressões excluídas por vírgulas. O filtro da descrição procura cada trecho independentemente de acentos e maiúsculas, inclusive em frases negativas.

## Seletores do perfil

- Em Cargos, selecione áreas e, se desejar, tipos de contrato e senioridade. Os termos adicionais no título ampliam a busca por área. Use Enter para incluir um termo e o botão × para retirá-lo. O filtro aceita qualquer uma das áreas marcadas. Níveis e contratos restringem os resultados quando a informação estiver explícita.
- Em Locais, comece a digitar uma cidade ou região e selecione a sugestão. Clique em Países e territórios para escolher destinos com bandeiras. A busca considera qualquer um dos destinos selecionados. As escolhas não representam autorização para trabalhar. Consulte as [fontes e a cobertura](geo/FONTES.md).
- Em Disponibilidade, escolha início, turnos, fuso opcional e idiomas com o respectivo nível. Início e fluência podem responder a perguntas compatíveis nos formulários reconhecidos.
- Em Cartas, a opção padrão personaliza cada carta. O modelo local seleciona temas da descrição e competências confirmadas que aparecem no anúncio. Frases predefinidas compõem o texto em português ou inglês. Sem evidências suficientes, a carta fica em branco. Se preferir, use uma apresentação fixa ou desative as cartas. O perfil mantém o texto fixo mesmo no modo automático.

## Envio automático autorizado

Em Meu perfil informe nome, sobrenome, e-mail e opcionalmente telefone. Confirme os dados e salve. Selecione uma vaga compatível da Greenhouse e clique em **Autorizar envio automático**. Verifique as condições da vaga e se a empresa permite a automação. Confira o endereço, os dados e use o PDF salvo ou selecione outro arquivo. O PDF selecionado permanece no seletor da aba até você trocar ou recarregar. Confira a prévia de cada carta. No envio autorizado, quando o formulário oferece campo de carta, o app prioriza o anexo carta.pdf ou usa o campo de texto se não houver anexo. Sem campo identificado, envia somente os demais dados autorizados. Se o destino ou a carta mudar, revise de novo. O botão de preenchimento parcial continua limitado aos dados de contato.

Ao autorizar essa candidatura o agente abre a página, tenta preencher os campos reconhecidos, anexa o arquivo e tenta clicar em enviar. Respostas ausentes, consentimentos, login, CAPTCHA e formulários desconhecidos podem exigir conclusão manual. Confira a janela do navegador. Se o clique ficar sem confirmação reconhecida, a tentativa fica em Conferir envio e não há repetição automática. A confirmação detectada na tela não é garantia de recebimento pela empresa. Confirme no seu e-mail.

O Windows abre o painel e os links manuais no navegador padrão. Ao iniciar, o programa consulta o padrão para HTTPS. Firefox usa Selenium e geckodriver, Chrome e Edge usam Playwright. Outros navegadores ficam no modo manual. Reinicie o painel após mudar o padrão do Windows. Cada navegador usa uma pasta de automação própria em private, separada do perfil pessoal. Faça login nessa janela quando solicitado. O site determina por quanto tempo a sessão dura. Se precisar concluir manualmente, confira se o anexo ainda está disponível e selecione o PDF novamente se necessário.

## Operação

A busca periódica é opcional em Meu perfil. Roda a cada seis horas com o painel em execução, sem enviar candidaturas. A máquina precisa estar ligada e conectada. Falhas de fonte preservam o histórico. Se o site retirar a vaga, o painel indica que ela saiu da fonte. A aba de vagas abertas não garante elegibilidade.

Todo o diretório private é pessoal. Contém texto do currículo, dados do perfil, notas, banco SQLite e, após uso assistido, dados do navegador. O banco não é criptografado pelo app. Use uma conta Windows privada. Não compartilhe a pasta completa. Para reiniciar do zero sem perder dados, feche o programa e o navegador assistido e renomeie private para uma pasta de backup fora do projeto. Há um único perfil por instalação.

## Instalação limpa

Windows, Python 3.11 com py launcher e Mozilla Firefox, Google Chrome ou Microsoft Edge. Na primeira automação no Firefox, o Selenium Manager poderá baixar o geckodriver. A primeira execução de Iniciar.cmd instala dependências em .venv se necessário. A instalação preparada no computador original utiliza .runtime com pacotes Python locais e dependências adicionais instaladas no ambiente virtual. No PowerShell, para uma cópia nova:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

Na instalação preparada troque .venv por .runtime. A linha de comando também aceita main.py refresh e main.py import "C:\caminho\curriculo.pdf". A troca guarda o novo arquivo e o texto extraído, preserva os dados salvos e solicita nova confirmação do perfil. São aceitos PDFs com texto de até 15 páginas e 8 MB.

Veja a [arquitetura atual](ARCHITECTURE.md).
