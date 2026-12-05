# Jev: segurança em espaço confinado (PET NR-33) com a linguagem Maned

**Autor:** Herick Hoelscher ([@herickhoelscher](https://github.com/herickhoelscher)) e grupo (coautores no commit)
**Testado com:** Maned 0.4.3 no Windows com WSL2 (Ubuntu 22.04) e workers Bark em VMs QEMU
**Código:** [herickhoelscher/jev-pet-espaco-confinado](https://github.com/herickhoelscher/jev-pet-espaco-confinado)

Trabalho da pós-graduação sobre a linguagem **Maned**, aplicada a um caso de segurança do trabalho. Para o passo a passo de instalação e uso, veja o [TUTORIAL.md](TUTORIAL.md). English: [../en/README.md](../en/README.md).

## O problema

Equipes que entram em espaços confinados precisam de uma **PET** (Permissão de Entrada e Trabalho, NR-33) e precisam cumprir várias etapas antes e durante a atividade. Alguns exemplos de espaço confinado: caixas subterrâneas, galerias de cabos, câmaras transformadoras e tanques.

As etapas são:
- EPI, com a foto dele no aplicativo;
- curso NR-33;
- medição de gases;
- vigia;
- bloqueio de energia;
- plano de resgate.

O projeto responde duas perguntas:

1. **Qual o risco deste relato e qual etapa falhou?** Cada relato de atividade, em texto, recebe:
   - um nível de risco: baixo, médio ou alto;
   - a etapa da PET que falhou, ou "nenhuma".
2. **Qual etapa mais evita acidente?** Para isso, um programa analisa um histórico de atividades.

## As partes do projeto

| Parte | O que é |
|---|---|
| **Maned** | Linguagem de programação feita para cálculo distribuído, que usa só números inteiros. Todo o cálculo do projeto está em programas `.mnd`. |
| **Jev (System One)** | O classificador de relatos. Foi construído seguindo o tutorial System One da Maned e adaptado para a PET. A interface fica em `http://localhost:8808`. |
| **Memória** | Uma tabela de contagens que aprende com cada resposta. Quando reconhece um relato, responde sozinha em milissegundos. |
| **XLM-R** | Modelo de linguagem que roda na VM xlm. Transforma o relato em um vetor de 1024 números e escolhe a resposta mais parecida. É chamado só quando a memória não tem certeza. |
| **Laboratório** | O PC (controlador) e três workers Bark em máquinas virtuais: worker1 (10.0.0.21), worker2 (10.0.0.22) e xlm (10.0.0.23). Inclui os casos `.mnd` que mostram a Maned distribuindo cálculo entre as máquinas. |

## Como o Jev responde um relato

1. **O relato chega em texto.**
2. **A Maned transforma o texto em números**, usando o tokenizador do XLM-R.
3. **A memória (`01_lookup.mnd`) procura relatos parecidos** que já aprendeu. Se conhece o relato e tem certeza suficiente, responde na hora.
4. **Se não tem certeza, o relato vai para o XLM-R (`02_xlm_classify.mnd`)**, na VM xlm. Ele compara o vetor do relato com cada resposta possível. Cada resposta é representada:
   - por uma descrição escrita;
   - por um protótipo, que é a média dos relatos de treino dela.
5. **Quando o XLM-R está confiante, a memória aprende a resposta (`03_record.mnd`).** Da próxima vez, ela mesma responde.
6. **Cada resposta sai com uma cor**, que mostra a certeza da memória:
   - verde: responde sozinha;
   - amarelo: conferir;
   - vermelho: revisão humana.

A análise das etapas (`07_analise_etapas.mnd`) roda à parte. Ela compara a taxa de acidente com e sem cada etapa.

## Dados

Todos os dados são **fictícios**, escritos para este trabalho. Não são dados de nenhuma empresa.

| Dado | Quantidade |
|---|---|
| Relatos de treino | 126 |
| Variações (os mesmos casos com outras palavras) | 42 |
| Relatos inéditos (nunca vistos pelo sistema) | 42 |
| Respostas possíveis | 10 (3 níveis de risco + 7 etapas) |
| Descrições candidatas testadas | 100 |
| Atividades no histórico da análise | 2000 |

## Resultados

Acerto nos relatos inéditos, que é o número honesto:

| Pergunta | Acerto |
|---|---|
| Nível de risco | 76,1% |
| Etapa que falhou | 88,0% |

Quando a memória já conhece o relato, a resposta cai de cerca de 550 ms para cerca de 190 ms.

Na análise das 2000 atividades:
- a **medição de gases** é a etapa que mais evita acidente: 31,2% de acidentes sem ela e 5,7% com ela;
- o **plano de resgate** é a etapa que mais evita que o acidente seja grave.

## Estrutura do repositório do projeto (https://github.com/herickhoelscher/jev-pet-espaco-confinado)

| Pasta ou arquivo | O que tem |
|---|---|
| `jev-seguranca-trabalho/` | O Jev: programas `.mnd`, relatos, interface e os `.bat` para rodar no Windows. |
| `laboratorio/` | O laboratório com as 3 VMs e os casos da Maned. |
| `Como rodar o Jev PET em espaco confinado/` | Este README e o tutorial em português. |
| `How to run the Jev confined space PET/` | O README e o tutorial em inglês. |
| `ABRIR_JEV.url` | Atalho para abrir o Jev no navegador. |
| `ABRIR_NO_VSCODE.bat` | Abre o projeto no VS Code. |

## Créditos

A linguagem Maned, o Bark, o worker XLM-R e o tutorial System One são de Fabiano Dicheti ([maned-lang.com](https://maned-lang.com)). Este repositório traz o laboratório, a adaptação para a PET em espaço confinado e os scripts para rodar tudo no Windows.
