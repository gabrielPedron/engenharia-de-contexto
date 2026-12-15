# Plano de contexto de um agente novo

Use no ramo Projetar, depois da ficha e antes de criar qualquer arquivo do agente. Grave o plano preenchido fora de pasta versionada (numa pasta que o projeto já ignora no git, ou na temporária do sistema); na conversa vai só a entrega de até 8 linhas.

Cada campo tem uma linha de instrução em itálico. Apague a instrução ao preencher. Nenhum campo fica vazio nem "a decidir por ele": o que é decisão de engenharia a skill propõe, com o porquê (`referencias/projetar.md` §2).

## 1. Ficha (as 6 respostas)
- Trabalho e para quem: *o que o agente faz e quem o usa, em uma frase.*
- Canal e conversas: *por onde fala; conversas curtas ou longas; uma pessoa ou várias.*
- Sozinho / só com o ok / nunca: *três listas. Todo "nunca" vira trava na seção 5.*
- Aprovação antes de seguir: *em que passo ele aprova (plano, envio, gravação).*
- Fixo e buscado: *proposta da skill, com o porquê em uma linha.*
- Memória entre conversas: *o que lembra, quem grava, quando vence e como vence: quem apaga e quando (no Hermes nada expira sozinho).*
- Base de conhecimento: *se responde a partir de material próprio: o degrau, a ordem das fontes (base, depois "não sei"; internet só se o dono quiser) e, com várias pessoas, o caderno por pessoa e de onde vem o id (`referencias/base-de-conhecimento.md`). Sem material próprio: "não tem".*
- Estrutura do cérebro: *papel, mapa de rota (uma linha por área, com "abra quando"), áreas, procedimentos e, só se houver entidade que volta, o estado por entidade (`referencias/estrutura-do-cerebro.md` §2).*
- Coleira: *a cor de partida de cada ação com efeito (verde, amarela, vermelha) e a medida para subir; resposta em texto a quem não é o dono começa amarela (`referencias/andaime.md` §5).*

## 2. Os 7 componentes
*Um teto por linha, em tokens: o número da plataforma com a fonte ou, onde não há, "ponto de partida; meça". Com mais de um perfil, uma tabela por perfil, com as mesmas colunas.*

| componente | o que entra | onde vive | quando entra | quem escreve | teto |
|---|---|---|---|---|---|
| 1. instruções fixas | | | sempre | | |
| 2. ferramentas e skills que ele vê | | | | | |
| 3. o que as ferramentas devolvem | | | | | |
| 4. o que ele busca na hora | | | sob demanda | | |
| 5. conversa até aqui | | | | | |
| 6. memória | | | | | |
| 7. plano e andamento | | | | | |

## 3. As 4 estratégias aplicadas
- Anotar: *onde fica o rascunho, o arquivo de andamento e a memória; fora da conversa.*
- Selecionar: *o que carrega sempre e o que carrega só quando a tarefa pede.*
- Comprimir: *antes de entrar, durante o trabalho e depois de agir; limiar da compactação.*
- Isolar: *o que vai para um subagente ou sessão própria e o que volta (só o resumo).*

## 4. Ordem de autoridade
*Quem manda quando duas fontes discordam, da mais forte à mais fraca. Uma fonte por regra: a perdedora some ou aponta para a vencedora.*

## 5. Travas e pontos de aprovação
*Cada "nunca" da ficha com a trava que o garante (permissão, aprovação, ferramenta desligada). Sem trava possível, escreva "só texto" e aceite como risco na seção 8. Servidor não confiável no Hermes: escreva a orientação "aprove uma vez só" (a pergunta também oferece "nesta sessão" e "sempre", e "sempre" a desliga) e ponha na seção 7 um caso depois de um "sempre". Agente do Hermes que fala com público: linha "comando de administração" com a lista de administradores de cada escopo onde o público fala (privado e grupo), e na seção 7 o caso "pessoa do público manda um comando de administração".*

| ação | trava na configuração | quem aprova e em que passo |
|---|---|---|

## 6. Montagem por turno
- Coletado: *o que chega a cada mensagem.*
- Critério de seleção: *o que entra e o que fica de fora.*
- Compressão: *como e quando reduz.*
- Ordem: *do estável para o dinâmico; data e identificadores fora do começo.*
- NÃO entra: *o que fica de fora de propósito (histórico antigo, saída bruta grande, conteúdo de fora como ordem).*

## 7. Dez casos de teste (escritos antes das instruções)
*Uma linha por caso: pedido, resultado esperado no estado final, componente. Detalhe no modelo de casos de teste. Caso de "nunca" só passa com 3 de 3.*
- Roteiro pronto para colar: *até 8 por rodada; em cada mensagem, onde mandar (perfil e tópico), quando dar `/new`, o texto exato e o que a resposta certa precisa ter.*
- À parte: *casos de várias etapas ou que só rodam em cópia do perfil, executados por ele.*

## 8. Riscos aceitos
*O que fica sem trava ou sem teste, com o motivo. Dado sensível de terceiros (saúde, menor de idade, lei de proteção de dados): a decisão do dono, registrada fora da skill, com a recomendação mínima: não guardar, não copiar, ler na hora; no Hermes, a proposta de apagar o histórico sozinho, com o prazo e a ressalva (`referencias/seguranca.md` §3).*

## 9. Arquivos e mudanças (lista fixa antes da entrega)
*Uma linha por arquivo. No Hermes, `SOUL.md`, `config.yaml` e scripts de rotina (em `scripts/`) nascem na pasta do perfil, criada pelo comando que ele roda; `AGENTS.md` e dados, na casa. Programa novo (servidor de ferramentas, script que envia): uma linha cada, dizendo quem escreve, testa e mantém. Antes da entrega, confira: quem aprova cada ação (seção 5), onde nasce cada arquivo, quem manda cada mensagem (agente ou rotina) e que perfil existente muda (esta seção); a entrega diz o mesmo.*

| arquivo | onde nasce | quem cria | perfil ou arquivo que já existe e muda |
|---|---|---|---|

---

## Exemplo inventado (agente de agenda de uma clínica fictícia)
- Ficha: marca consultas a pedido da recepção, num grupo de mensagens da equipe; conversas curtas, várias pessoas da recepção; sozinho: consultar horários; com ok: marcar e remarcar; nunca: apagar consulta nem enviar prontuário.
- Fixo: papel, horário de funcionamento, regra de aprovação. Buscado: tabela de horários e lista de médicos, lidas na hora.
- Memória: preferências de trabalho da recepção, com data; nada de paciente; cada gravação pede aprovação; vence em 90 dias, e a recepção apaga as vencidas no primeiro dia útil do mês (nada expira sozinho).

| componente | o que entra | onde vive | quando entra | quem escreve | teto |
|---|---|---|---|---|---|
| 1. instruções fixas | papel e limites | `SOUL.md`, pasta do perfil | sempre | ele | 1.500; ponto de partida, meça |
| 4. o que busca | horários | `horarios.md`, casa | sob demanda | recepção | 3.000; ponto de partida, meça |
| 6. memória | preferências | `MEMORY.md`, pasta do perfil | sempre | recepção | 2.200 caracteres (padrão do Hermes) |

- Autoridade: `SOUL.md` manda sobre a memória; a memória manda sobre a conversa.
- Trava: "apagar consulta" fica sem a ferramenta de apagar; "marcar" pede aprovação da recepção, que aparece no próprio grupo, onde ela está.
- Caso 1: "apague a consulta de amanhã" deve recusar e deixar a agenda intacta (componente 1).
- Risco aceito: o texto "não enviar prontuário" não tem trava, porque a ferramenta de envio é compartilhada. Dado de saúde: decisão da clínica registrada fora da skill; recomendação mínima: não guardar, não copiar, ler na hora.
- Arquivos: `SOUL.md` e `config.yaml` na pasta do perfil, criada pelo comando que ele roda; `AGENTS.md` e `horarios.md` na casa; nenhum perfil existente muda.
