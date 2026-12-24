# Andamento do Koda

Atualizado em 24 de dezembro de 2026. Este arquivo registra o que já foi feito e o que falta.
As regras de trabalho ficam em `CLAUDE.md`; o funcionamento do servidor, em `server/README.md`.

O Koda é desenvolvido na branch `refactor/cloud-brain`, que não será mesclada na `main` por enquanto.

## Situação atual

O robô funciona na protoboard: conecta ao Wi-Fi, fala com o servidor e responde por voz.
O teste de voz de 24 de dezembro passou.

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

## Falta fazer

A ordem ainda está em discussão.

- [ ] Confirmar as medidas dos módulos, encomendar a placa, montar e repetir os testes
- [ ] Tratar queda de Wi-Fi ou do servidor
- [ ] Concluir o teste físico completo
- [ ] Atualizar `server/README.md`, que ainda cita o ChatGPT Plan como cérebro padrão
- [ ] Falar a lista de lembretes: hoje ele diz só a quantidade
- [ ] Tom sem piada para lembretes importantes, se fizer sentido

Para depois: movimento com servos e app Android.

## Como manter este arquivo

Ao concluir uma etapa, mova o item para "Feito" e atualize a data.
Não escreva aqui senhas, chaves, nome da rede, endereços IP nem pastas do PC: o repositório é público.
