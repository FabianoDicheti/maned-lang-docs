# Construa um mapa de busca em Maned

Escreva um programa em Maned que estima onde uma pessoa perdida pode estar do dia 1 ao 7 a partir da última posição conhecida, o LKP (*Last Known Position*). Você vai montar os estados, escrever a matriz de transição e propagar a probabilidade usando terreno e hidrografia. O exercício fornece dados sintéticos e um visualizador local. Ao final, compare o seu modelo com a implementação original.

[Read in English](../en/README.md)

## Instalar

Use o repositório completo, com `resgate.mnd` e `sintetico.mnd` na raiz. Você precisa de Bash, `curl`, Python 3.8+ (biblioteca padrão), Maned 0.4.3 com o worker Bark e um navegador moderno. O instalador fixa a versão do Maned e precisa de internet. O cenário roda offline depois da instalação. Em Debian ou Ubuntu, caso faltem as dependências do sistema, instale com `sudo apt-get update && sudo apt-get install -y bash curl python3 ca-certificates`.

No **Windows PowerShell**, confira sua distribuição com `wsl -l -v`. Se você ainda não tem WSL, rode `wsl --install -d Ubuntu` no PowerShell como administrador e conclua a configuração do Ubuntu. No PowerShell, a partir da raiz do repositório, entre no tutorial e abra o Bash do WSL.

```powershell
Set-Location .\tutorial\pt-br
wsl -- bash
```

No Linux ou macOS, entre em `tutorial/pt-br` a partir da raiz do repositório. Execute os comandos abaixo no **mesmo Bash**, dentro de `tutorial/pt-br`. O arquivo [lkp.json](dados-exemplo/lkp.json) já configura o LKP na linha 6, coluna 4. Você pode editar `row` e `column` (inteiros de 0 a 20) antes de preparar os dados.

```bash
bash codigo/install.sh
export PATH="$HOME/.local/share/maned-rescue-tutorial/0.4.3/bin:$PATH"
```

## Construir a aplicação

Siga o [guia de construção em Maned](docs/00-construir.md) para criar `work/mine/search.mnd` a partir de um arquivo vazio. Você vai executar cada parte à medida que acrescenta os flows de estados, transições, propagação e comparação com o perfil publicado de Koester.

Para conferir a solução pronta antes de escrever a sua, rode os comandos abaixo no mesmo Bash. As duas execuções mudam apenas o bônus do rio.

```bash
maned-run codigo/two_cells.mnd
python3 codigo/scenario.py prepare work/build --lkp dados-exemplo/lkp.json
python3 codigo/scenario.py build work/build --lang pt-BR
python3 codigo/scenario.py prepare work/build-no-river --lkp dados-exemplo/lkp.json
python3 codigo/scenario.py build work/build-no-river --lang pt-BR --river-bonus-q 0
```

Para abrir os dois mapas, use o navegador do sistema. No Windows, saia do Bash com `exit` e execute abaixo no PowerShell, ainda em `tutorial/pt-br`.

```powershell
Invoke-Item .\work\build\map.html
Invoke-Item .\work\build-no-river\map.html
```

No macOS, rode `open work/build/map.html work/build-no-river/map.html`. Em Linux com interface gráfica, rode `xdg-open work/build/map.html` e `xdg-open work/build-no-river/map.html`. Também é possível abrir os arquivos pelo menu do navegador.

Cada cenário tem entradas em `dados/`, saídas em `saida/`, os logs `prepare.log` e `build.log` e um `map.html`. `--move-q` aceita de 0 a 10000, uma chance de movimento de 0 a 1 por passo. `--river-bonus-q` aceita de 0 a 20000, um acréscimo de 0 a 2 ao peso de um destino no rio. `--source` seleciona o seu arquivo Maned. Para testar outro LKP ou parâmetro, use outra pasta sob `work/` e repita `prepare` e `build`.

## Resultados esperados

- Duas células em Maned com saídas `p1 = [7500, 2500]` e `p2 = [6875, 3125]`.
- Em cada cenário, `lkp_ok`, `rows_ok` e `mass_ok` valem 1. O mapa exibe 441 células e permite selecionar o dia e a camada de altitude.
- No dia 7, o pico é (11, 13), com 4,000087% e 31 células no contorno prioritário. Com bônus de rio zero, o pico é (12, 13), com 2,435326% e 42 células no contorno. Consulte os sete dias em `saida/summary.csv`.

## Aprofundar e comparar

1. [Definir o problema e preparar as camadas](docs/01-dados.md)
2. [Traduzir o comportamento e o terreno em pesos](docs/02-perfil.md)
3. [Montar e propagar a cadeia de Markov](docs/03-markov.md)
4. [Executar o modelo original e interpretar o mapa](docs/04-mapa.md)

Verificação em Debian 13 x86-64 no WSL 2, com Bash 5.2.37, Python 3.13.5 e Maned 0.4.3 (build `734ec0b`). Cada etapa do guia foi executada. Os CSVs dos dois cenários coincidiram byte a byte entre idiomas, e os mapas foram testados no Edge 158.0.4370.61. O capítulo 4 registra o escopo da verificação do modelo original. Verificado também no macOS 26 (Apple silicon) com Python 3.14 e o mesmo build do Maned: todas as etapas rodaram, os CSVs em en e pt-br coincidiram byte a byte e os dois resultados do dia 7 acima foram reproduzidos exatamente.
