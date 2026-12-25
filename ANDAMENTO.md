# Andamento do Koda

Atualizado em 24 de dezembro de 2026. Este arquivo registra o que já foi feito e o que falta.
As regras de trabalho ficam em `CLAUDE.md`; o funcionamento do servidor, em `server/README.md`.

O Koda é desenvolvido na branch `refactor/cloud-brain`, que não será mesclada na `main` por enquanto.

## Situação atual

O robô funciona na protoboard: conecta ao Wi-Fi, fala com o servidor e responde por voz.
O teste de voz de 24 de dezembro passou.

Ao plugar o Koda no USB do PC, `tools/koda_usb.ps1` abre a API minimizada; ao desplugar, fecha depois de um minuto.
O vigia começa com o Windows e se instala uma vez, com `.\tools\koda_usb.ps1 -Instalar`.
Ele só reage ao número de série da placa atual: ao trocar a ESP32, troque o número no script.

| Parte | O que é | Onde roda |
| --- | --- | --- |
| Cérebro | Gemini, plano gratuito | Internet |
| Ouvido | faster-whisper `small` | PC |
| Voz | Kokoro `pm_santa` | PC |
| Corpo | ESP32-S3, INMP441, MAX98357A e OLED SSD1306 | Robô |

## Feito

- [x] Conversa por voz, com a palavra "Koda" para acordar e resposta em partes
- [x] Hora, volume, sono e despertar por voz, sem usar o Gemini
- [x] Histórico de conversa e memória de longo prazo
- [x] Criar, listar, editar e cancelar lembretes
- [x] Olhos animados, com transições de sono
- [x] Cérebro Gemini, com modelos de reserva
- [x] Ambiente refeito depois da formatação do PC: firmware compilado e gravado, 390 testes do servidor passando
- [x] Projeto da placa (PCB) v1.1, ainda não fabricada; os arquivos ainda não estão neste repositório
- [x] Voz nova, Kokoro `pm_santa`, aprovada no robô
- [x] Chiado durante a fala resolvido com a troca da voz e da conversão do áudio para 32 kHz
- [x] Lembretes falados na hora marcada, com frases bem-humoradas; testados no robô em 24 de dezembro
- [x] Pedidos de lembrete mais naturais, inclusive com segundos e "amanhã"
- [x] Perda de áudio do microfone corrigida: a tela não bloqueia mais a escuta
- [x] Data e hora atuais informadas ao Gemini
- [x] Resposta falada e variada quando ele ouve só "Koda"
- [x] Pedidos longos: até 30 segundos de fala, com pausas de até 0,8 segundo
- [x] Reconexão sozinha ao Wi-Fi e à API, com falas ao ligar e aviso na tela enquanto procura
- [x] API abre ao plugar o Koda no USB, inclusive ao replugar rápido
- [x] Bloco de Notas por voz: "abre o bloco de notas e escreve..." salva a nota em `Documentos\Notas do Koda` e a abre
- [x] Limpeza: testes em `server/tests`, `server/README.md` atualizado e código sem uso removido, incluindo OpenRouter e Piper
- [x] Uso do Gemini por voz: "quanto já usei do Gemini?" responde a porcentagem do dia; falta testar no robô

## Testes de 24 de dezembro

- **No robô, por voz:** Marcos testou a conversa e o Bloco de Notas e aprovou os dois; a voz também foi aprovada.
- **No robô, pelo USB:** com a API fechada, ela voltou em 8 a 10 segundos depois de plugar; com ela aberta, não abriu outra.
- **Só em simulação:** a API fechar sozinha depois de um minuto com o Koda desplugado.
- **Automáticos, no Windows:** 414 testes do servidor passaram; o firmware compilou sem erros nem avisos.
- **Peso da API no PC:** parada, quase nada; ao responder, cerca de 3 segundos com média de 35% do processador.

## Limites conhecidos

- Ele não ouve enquanto fala, e a API precisa do PC ligado.
- Um pedido termina depois de 0,8 segundo de silêncio ou ao chegar a 30 segundos.
- Bloco de Notas: abrir e escrever na mesma frase. O Gemini só cria textos conhecidos, como lista, poema ou mensagem;
  o resto é escrito como foi ditado. É o único programa que ele pode abrir.
- O uso do Gemini é uma estimativa: o servidor conta os próprios pedidos e não vê outros usos do mesmo projeto Google.

## Falta fazer

A ordem ainda está em discussão.

- [ ] Confirmar as medidas dos módulos, encomendar a placa, montar e repetir os testes
- [ ] Concluir o teste físico completo
- [ ] Gravar o robô de novo: o aviso da tela mudou para "Esperando a API", mas o robô ainda mostra "Procurando no PC"
- [ ] Falar a lista de lembretes: hoje ele diz só a quantidade
- [ ] Tom sem piada para lembretes importantes, se fizer sentido

Para depois: movimento com servos e app Android.

## Como manter este arquivo

Ao concluir uma etapa, mova o item para "Feito" e atualize a data.
Não escreva aqui senhas, chaves, nome da rede, endereços IP nem pastas do PC: o repositório é público.
