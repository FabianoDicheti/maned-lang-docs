# System One (Kotlin) com o worker no Proxmox

Esta pasta documenta como rodamos o **System One** do Fabiano Dicheti na
**edição Kotlin** ([`tutorials/system-one-kotlin`](../../../system-one-kotlin)), com o
worker XLM-RoBERTa rodando como **máquina virtual no Proxmox VE**, em vez de
um computador sobrando que dá boot por um pendrive.

O System One responde perguntas tipadas sobre textos curtos ("esta mensagem é
urgente, pode esperar ou precisa de cuidado?"). Uma **memória** local de
contagens responde em milissegundos quando já viu o texto. Quando não viu, ela
pergunta a um **professor**, o XLM-RoBERTa large rodando num worker na rede
local, e grava a resposta quando o professor está confiante. Assim, da próxima
vez, o mesmo texto sai da memória. Toda conta é um programa `.mnd` da
linguagem Maned, só com inteiros; o app Kotlin cuida de arquivos, processos,
HTTP e JSON.

```
Mac                                                   Host Proxmox
┌───────────────────────────────────────┐            ┌──────────────────────────────┐
│ App Kotlin (Decide.kt, Serve.kt)      │            │ VM 4780 "maned-xlm"          │
│   01_lookup.mnd  dentro do app        │  HTTP      │   kernel Bark                │
│   02_xlm_classify.mnd  via maned-run ─┼──:4780────▶│   serviço maned-xlm-bark     │
│   03_record.mnd        via maned-run  │            │   XLM-R large, int32, 1,85GB │
│ interface  http://127.0.0.1:8808      │            └──────────────────────────────┘
└───────────────────────────────────────┘
```

O tutorial do professor parte de um worker físico. Uma VM também funciona,
mas só com algumas configurações do QEMU que não são óbvias: tipo de máquina,
cache do disco, política do timer e ordem de boot. Este guia existe para
registrar essas configurações e os problemas que levaram a cada uma.

## Conteúdo

- **[TUTORIAL.md](TUTORIAL.md)**: o passo a passo. Cobre o ambiente Kotlin no
  Mac, a instalação do Maned, as primeiras respostas sem worker, a criação da
  VM do worker com comandos `qm`, o envio do modelo, o uso do dia a dia e uma
  tabela de problemas e soluções.

## Testado com

| | versão |
|---|---|
| Mac | macOS em Apple Silicon (arm64) |
| Maned | 0.4.3 (`maned-run`, binding Kotlin `dev.maned:maned:0.4.3`) |
| JDK | OpenJDK 22.0.1 (do 22 ao 25; o 26 ainda não compila) |
| Gradle / plugin Kotlin | Gradle 9.9.3 / Kotlin 2.3.21 |
| Proxmox VE | 9.0.3 (QEMU 10.0.2), Intel Core i5-7400 (AVX2) |
| Imagem do worker | `maned-xlm-usb.img`, Bark v0.1 (`ebe88bca4d1c`) |

## Créditos

A linguagem Maned, o System One, o kernel Bark e a imagem do worker
`maned-xlm` são do Fabiano Dicheti. Esta pasta só acrescenta as anotações
necessárias para rodar tudo no Proxmox. Material original:

- Projeto: [`tutorials/system-one-kotlin`](../../../system-one-kotlin)
- Tutorial: <https://maned-lang.com/tutorial.html>
- Máquinas worker: <https://maned-lang.com/bark-machines.html>
