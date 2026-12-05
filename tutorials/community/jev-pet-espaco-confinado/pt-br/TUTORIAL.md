# Como rodar o Jev de segurança em espaço confinado (PET NR-33) com a linguagem Maned

Este tutorial mostra como instalar, ligar e usar o projeto no Windows: as 3 máquinas virtuais (worker1, worker2 e xlm), o Jev em `http://localhost:8808` e os casos da linguagem Maned.

Todos os relatos e atividades do projeto são fictícios.

## 1. O que você precisa

- Windows 10 ou 11 com WSL2 e Ubuntu 22.04.
- Virtualização ligada na BIOS (SVM Mode na AMD, VT-x na Intel).
- 16 GB de RAM no mínimo (32 GB recomendado). A VM xlm, que roda o XLM-R, usa 8 GB.
- Uns 5 GB livres em disco.
- Internet na primeira vez (para baixar os pacotes e o modelo XLM-R de 1,85 GB).
- VS Code (opcional, para rodar os casos pelo editor).

### Ligar a virtualização na BIOS (só uma vez)

Exemplo na placa ASUS TUF B450M:

1. Reinicie o PC e aperte `Del` no boot.
2. Aperte `F7` (Advanced Mode).
3. Vá em Advanced > CPU Configuration > SVM Mode = Enabled.
4. Aperte `F10` para salvar.

Sem isso o Ubuntu (WSL2) não liga e mostra "verifique se a virtualização está habilitada no BIOS".

## 2. Instalar (só na primeira vez)

O código do projeto está em https://github.com/herickhoelscher/jev-pet-espaco-confinado. Baixe com `git clone https://github.com/herickhoelscher/jev-pet-espaco-confinado` ou pelo botão **Code > Download ZIP** do GitHub e descompacte numa pasta do Windows. Os passos abaixo partem dessa pasta.

1. Na pasta `laboratorio`, dê dois cliques em `INSTALAR_E_RODAR.bat`. Ele:
   - instala o laboratório no Ubuntu;
   - liga o worker1 e o worker2;
   - roda os 13 casos.

   No fim deve aparecer `RESULTADO: todos os casos passaram`.
2. Na pasta `jev-seguranca-trabalho`, dê dois cliques em `JEV_INSTALAR_E_RODAR.bat`. Ele:
   - baixa o modelo XLM-R;
   - prepara a VM xlm;
   - treina e avalia a memória;
   - abre o Jev no navegador.

Nenhum dos dois pede senha. As etapas de administrador rodam sozinhas com `wsl -u root`.

## 3. Ligar o projeto (todo dia)

1. Na pasta `jev-seguranca-trabalho`, dê dois cliques em `JEV_ABRIR.bat`.
2. Espere abrir:
   - **3 janelas de VM**: worker1 (10.0.0.21), worker2 (10.0.0.22) e xlm (10.0.0.23). Cada uma mostra o nome, o IP, o status `READY` e as últimas linhas do log;
   - **uma janela de terminal** chamada "Jev - PET em espaco confinado";
   - **o navegador** em `http://localhost:8808` (o Jev).
3. Deixe a janela "Jev - PET em espaco confinado" aberta. Fechar ela desliga o Jev.

Para abrir o Jev de novo no navegador, use o atalho `ABRIR_JEV.url` na raiz do projeto.

## 4. Usar o Jev (http://localhost:8808)

1. Em **Pergunta**, escolha o que quer saber:
   - **Nível de risco**: baixo, médio ou alto;
   - **Etapa que falhou**: EPI e foto, curso NR-33, medição de gases, vigia, bloqueio de energia, plano de resgate ou nenhuma;
   - **As duas**: as duas perguntas juntas;
   - **Livre**: sem respostas fixas.
2. Escreva o relato da atividade, ou clique em um dos exemplos.
3. Escolha a **Exigência para a memória responder sozinha**: Baixa, Média ou Alta.
4. Se quiser forçar o XLM-R a rodar sempre e ensinar a memória, ligue o **Modo treino**.
5. Clique em **Classificar**.

As cores mostram o quanto a memória tem certeza da resposta. Não são o nível de risco.

| Cor | Significado |
|---|---|
| Verde | A memória responde sozinha, em cerca de 10 ms. |
| Amarelo | A resposta sai, mas é bom alguém conferir. |
| Vermelho | Pouca certeza. Precisa de revisão humana. |

Quando a memória não tem certeza, o Jev pergunta ao XLM-R na VM xlm (cerca de 350 ms), e a resposta dele ensina a memória.

A aba **Análise das etapas** mostra qual etapa da PET mais evita acidente, calculada sobre 2000 atividades fictícias. Para ver no terminal, use `JEV_ANALISE.bat`.

## 5. Rodar os casos da Maned

As VMs precisam estar ligadas (passo 3). Escolha um dos três jeitos.

### Jeito A: CASOS.bat (o mais simples)

1. Na pasta `laboratorio`, dê dois cliques em `CASOS.bat`.
2. Ele mostra o código de cada caso. Aperte `Enter` para rodar e `Enter` de novo para ir ao próximo.

Por padrão roda os casos 04, 14, 07, 08 e 11.

### Jeito B: VS Code

1. Na raiz do projeto, dê dois cliques em `ABRIR_NO_VSCODE.bat`.
2. Abra um arquivo `.mnd` da pasta `laboratorio/casos`. Por exemplo, `14_mesma_conta_nos_tres.mnd`.
3. Aperte `Ctrl+Shift+B`. O caso roda no terminal de baixo do VS Code.

Outra forma: menu **Terminal > Run Task...** e escolha um caso da lista (Caso 04, 14, 07, 08, 10 ou 11).

### Jeito C: terminal do Ubuntu

1. Na pasta `laboratorio`, dê dois cliques em `TERMINAL.bat`.
2. Digite, por exemplo:

```
maned-run 14_mesma_conta_nos_tres.mnd --verify
```

Para listar os workers que respondem na rede, digite `maned-run devices`.

### Os casos

| Caso | O que mostra |
|---|---|
| 01 | Primeiro programa: notação pós-fixa, sem parênteses. |
| 02 | Uma camada neural só com inteiros. |
| 03 | O worker local (Bark VM) que vem com a Maned. |
| 04 | Uma conta vai para o worker1 e volta. |
| 05 | Uma sequência inteira de contas num único trabalho no worker1. |
| 06 | O worker1 calcula e o PC termina a conta. |
| 07 | worker1 e worker2 trabalhando ao mesmo tempo. |
| 08 | O worker1 calcula, o PC repassa e o worker2 termina. |
| 09 | Cadeia de Markov no worker2. |
| 10 | Treino de regressão dividido entre worker1 e worker2. |
| 11 | Fila de 4 trabalhos pesados no worker1. |
| 12 | O mesmo programa vira uma API HTTP. |
| 13 | A checagem do tutorial de PCA do professor. |
| 14 | A mesma conta no worker1, no worker2 e no PC, com resultados iguais. |

### Como saber que funcionou

- **No terminal** aparecem os resultados e a linha `verify: PASS`. Ela quer dizer que o PC refez a mesma conta sozinho e deu igual, bit a bit.
- **Nas janelas das VMs** aparecem as linhas do pedido chegando:
  - `[auth] login ok`;
  - `request path=/api/execute`;
  - `[exec] sync job ok`.

  Os valores do resultado não aparecem no log das VMs, só no terminal.
- As VMs não falam direto entre si. O PC leva o valor de uma para a outra.

## 6. Usar a máquina do professor como worker (opcional)

Isso só funciona se o PC que roda o Jev estiver na mesma rede que a máquina do professor. Pelo Parsec ou por acesso remoto, com o PC em outra rede, não funciona.

1. Teste a conexão no Prompt de Comando:

   ```
   curl http://IP_DO_PROFESSOR:4780/health
   ```

2. Feche a janela "Jev - PET em espaco confinado".
3. Na pasta `jev-seguranca-trabalho`, rode:

   ```
   JEV_ABRIR.bat IP_DO_PROFESSOR USUARIO SENHA
   ```

4. Para voltar ao worker xlm do seu PC, rode `JEV_ABRIR.bat` sem nada depois.

## 7. Desligar

Feche as janelas do Jev e das VMs. Para desligar tudo de uma vez, rode no Prompt de Comando:

```
wsl --shutdown
```

## 8. Problemas comuns

| Problema | O que fazer |
|---|---|
| O Ubuntu não liga ("virtualização") | Ligue o SVM Mode ou o VT-x na BIOS (passo 1). |
| O caso dá erro de conexão | As VMs estão desligadas. Rode o `JEV_ABRIR.bat`. |
| `localhost:8808` não abre | A janela "Jev - PET em espaco confinado" foi fechada. Rode o `JEV_ABRIR.bat` de novo. |
| O PC fica lento | Feche outros programas. O projeto usa cerca de 10 GB de RAM com as 3 VMs ligadas. |
| A VM xlm não sobe | Ela precisa de 8 GB. Aumente a memória do WSL em `%UserProfile%\.wslconfig` (`[wsl2]` e `memory=12GB`) e rode `wsl --shutdown`. |

As senhas dos workers ficam só no Ubuntu, em `~/.config/maned/`, e nunca nos arquivos `.mnd`.
