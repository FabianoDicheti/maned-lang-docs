# Tutorial: System One (Kotlin) com um worker XLM-RoBERTa no Proxmox

Este guia remonta o ambiente do zero em quatro partes:

1. **O Mac**: ferramentas do Kotlin, o Maned, o projeto e as primeiras
   respostas usando a memória semeada. Ainda não precisa de worker.
2. **A VM do worker**: uma VM no Proxmox que dá boot pela imagem `maned-xlm`
   e se instala no próprio disco.
3. **Ligar os dois**: credenciais, o modelo (1,85 GB), o provisionamento e o
   primeiro texto que o sistema aprende.
4. **Uso do dia a dia** e, por fim, uma tabela com **todos os problemas** que
   encontramos e como resolvemos.

Marcadores usados abaixo:

| marcador | significado |
|---|---|
| `PVE_IP` | o IP do host Proxmox |
| `WORKER_IP` | o IP que a VM do worker recebe por DHCP (aparece na tela dela) |
| `4780` | o ID da VM usado aqui; qualquer ID livre serve |

---

## 0. O que você precisa

**No Mac**
- macOS com Homebrew (<https://brew.sh>). O lado do Mac também roda em Linux,
  porque o build escolhe a biblioteca certa sozinho, mas este guia só foi
  testado no macOS.
- Uns 3 GB livres em disco, quase tudo para o modelo.

**No host Proxmox**
- Proxmox VE com acesso de root ao shell (SSH, ou o *Shell* da interface web).
- CPU x86-64 com **AVX2** (qualquer Intel ou AMD de mais ou menos 2013 para
  cá). Sem AVX2 o worker funciona, mas fica umas dez vezes mais lento.
- **8,5 GB de RAM** livres para a VM e **16 GB** num storage de VMs
  (`local-lvm` aqui).
- Uma bridge na sua rede local (`vmbr0` aqui), com um roteador que distribui
  endereços por DHCP.

**A rede.** O Mac e a VM precisam se enxergar: o worker escuta na porta TCP
**4780**.

---

## Parte 1. O Mac: do zero às primeiras respostas

### 1.1 Ferramentas

```sh
brew install git gradle
```

**JDK 22.** O binding Kotlin chama o motor do Maned pela API Foreign Function
& Memory do Java, que só ficou estável no JDK 22. **JDK 17 ou 21 não
servem**, embora parte do texto do projeto diga 17+. Instale um JDK 22 (usamos
o OpenJDK 22.0.1; os builds estão em <https://jdk.java.net/archive/>, ou use o
JDK 22 de qualquer fornecedor) e confira se o macOS o enxerga:

```sh
/usr/libexec/java_home -V          # precisa aparecer uma linha 22.x
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
java -version                      # openjdk version "22.0.1" ...
```

O `JAVA_HOME` só vale no terminal atual. Repita o `export` em cada terminal
novo, ou coloque essa linha no `~/.zshrc`. Se colocar, o JDK 22 vira o Java
padrão para tudo o que você rodar.

**Use do JDK 22 ao 25, não o 26 ou mais novo (por enquanto).** No JDK 26 o build para com
`Inconsistent JVM Target Compatibility Between Java and Kotlin Tasks ... 'compileJava' (26)
and 'compileKotlin' (25)`: o Kotlin 2.3.21 do projeto gera no máximo JVM 25. Se o
`/usr/libexec/java_home -V` listar vários JDKs, o `-v 22` acima já escolhe o certo.

**Maned** (as ferramentas `maned-run` e `maned-serve`):

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
maned-run --version                # maned-run 0.4.3 (0.4.2 ou mais novo serve)
```

Se aparecer `command not found`, o instalador mostrou em que pasta instalou.
Coloque essa pasta no `PATH` do `~/.zshrc` e abra um terminal novo.

### 1.2 O projeto

```sh
cd ~/Documents
git clone https://github.com/FabianoDicheti/maned-lang-docs
cd maned-lang-docs/tutorials/system-one-kotlin
```

**Daqui em diante, todo comando roda nesta pasta**, que o guia chama de
*pasta da edição*, a não ser que comece com um `cd` próprio. Os programas
`.mnd` apontam para os arquivos a partir dela.

### 1.3 Compilar o app Kotlin

```sh
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
(cd consumers/kotlin && gradle build -q 2>&1 | tail -3)
```

Se não aparecer nada, deu certo. O Gradle baixa o `dev.maned:maned:0.4.3` do
Maven Central, e o arquivo de build escolhe sozinho o jar com a biblioteca do
motor para o seu sistema e CPU.

### 1.4 Downloads pequenos e a memória

O modelo do tokenizador (5 MB) e as estatísticas de centralização (153 KB),
ambos conferidos pelo sha256:

```sh
./00_download.sh
```

Uma memória vazia e, em seguida, a semente: 147 textos que o worker já
ensinou, em inglês, português e alemão.

```sh
mkdir -p work/q/out work/ranges \
  && maned-run 00_init_memory.mnd > work/00_init_memory.log \
  && for f in memory.dqt memory.tsv labels.tsv descs.tsv labels_u.csv; do cp ../system-one-setup-agent/seed/$f work/; done \
  && wc -l work/memory.tsv
```

### 1.5 Primeiras respostas (sem worker)

```sh
cd consumers/kotlin
gradle run -q
gradle run -q --args='"Attention: the production server is down and customers cannot log in, please restart it now." urgent later careful'
cd ../..
```

O primeiro comando roda a demonstração: três linhas, uma de escolha, uma de
sim/não e uma de nota. O segundo faz uma pergunta. O esperado é
`via memory:known` em poucos milissegundos: a memória já viu esses textos e
respondeu sem modelo e sem rede.

Um texto que a memória **não** viu para com
`device::worker has no host field`. É o sistema pedindo o professor, que as
Partes 2 e 3 providenciam.

### 1.6 A interface no navegador

```sh
(cd consumers/kotlin && gradle run -q --args='--serve 8808')
```

Abra <http://127.0.0.1:8808>. Ctrl+C para. Textos semeados para colar:

- `Our monthly newsletter is out, with team photos from the summer picnic.` → later
- `Please review the attached contract amendment, clause 7 changes the liability cap.` → careful

---

## Parte 2. A VM do worker no Proxmox

Todos os comandos desta parte rodam **no host Proxmox**, como root.

### 2.1 Acesso ao shell

No Mac, crie uma chave uma vez (se ainda não tiver) e copie para o host:

```sh
ssh-keygen -t ed25519            # só se ~/.ssh/id_ed25519 não existir
ssh-copy-id root@PVE_IP          # pede a senha de root do Proxmox uma vez
ssh root@PVE_IP                  # daqui em diante, sem senha
```

O *Shell* da interface web (selecione o nó e depois *Shell*) também serve.

### 2.2 Baixar e conferir a imagem

```sh
mkdir -p /root/maned-xlm && cd /root/maned-xlm
curl -fLO https://github.com/FabianoDicheti/maned/releases/latest/download/maned-xlm-usb.img
curl -fLO https://github.com/FabianoDicheti/maned/releases/latest/download/SHA256SUMS
grep ' maned-xlm-usb.img$' SHA256SUMS | sha256sum -c      # precisa mostrar: maned-xlm-usb.img: OK
```

A imagem tem 24 MB. A `bark-usb.img`, na mesma página de releases, é outro
produto e não roda o System One.

### 2.3 Criar a VM

```sh
VMID=4780
qm create $VMID --name maned-xlm \
  --memory 8704 --balloon 0 --cores 4 --cpu host \
  --bios seabios --ostype other \
  --net0 virtio,bridge=vmbr0 \
  --sata0 local-lvm:16,cache=unsafe
```

Cada configuração tem um motivo:

| configuração | por quê |
|---|---|
| sem `--machine` (padrão **i440fx**) | no **q35**, o worker encontrava primeiro a controladora SATA embutida do chipset, que está vazia, e nunca via o disco |
| `--memory 8704 --balloon 0` | o worker precisa de 5078 MiB de RAM **acima de 4 GiB**. No i440fx, 8704 MB deixam 5632 MiB lá. O balloon fica desligado porque o sistema da VM não tem driver de balloon |
| `--cpu host` | repassa o AVX2 para a VM. O modelo de CPU padrão do Proxmox esconde essa instrução |
| `--bios seabios` | a imagem do worker e a instalação no disco usam boot legado |
| `--net0 virtio` | o worker tem driver virtio-net |
| `--sata0 ...,cache=unsafe` | o worker usa discos SATA (AHCI) e NVMe. O SeaBIOS não dá boot por NVMe, então use SATA. Sem `cache=unsafe`, a instalação falhava com timeouts de AHCI |

### 2.4 Anexar a imagem e o ajuste do timer

```sh
qm disk import $VMID /root/maned-xlm/maned-xlm-usb.img local-lvm
qm config $VMID | grep unused          # ex.: unused0: local-lvm:vm-4780-disk-1
qm set $VMID --ide0 local-lvm:vm-$VMID-disk-1 --boot order=ide0
qm set $VMID --args '-global kvm-pit.lost_tick_policy=discard -serial file:/root/maned-xlm/serial.log'
```

- No valor do `--ide0`, use exatamente o volume que aparece na linha
  `unused0`.
- A imagem vai no **IDE**: o SeaBIOS dá boot por ela, e ela fica fora da lista
  de discos do worker. Assim, a instalação do passo 2.5 só consegue escolher o
  disco SATA.
- **O `kvm-pit.lost_tick_policy=discard` é obrigatório.** Sem ele, o KVM
  reinjeta os ticks de timer perdidos. Com isso, o worker media o relógio da
  CPU (TSC) em uns 18 MHz em vez de uns 3000 MHz, o boot levava 70 s e todo
  timeout saía errado.
- O `-serial file:...` grava o log do kernel do worker no host. É opcional,
  mas foi assim que diagnosticamos todos os problemas deste guia
  (`tail -f /root/maned-xlm/serial.log`).

### 2.5 Primeiro boot: instalar no disco e definir as credenciais

```sh
qm start $VMID
```

Na interface web do Proxmox, abra o **Console** da VM e clique dentro dele
para que ele receba o teclado. A tela do worker mostra o nome, o tier da CPU
(`avx2`), a RAM, **o endereço IP** e `NOT READY: weights`. Essa última linha
está certa: o modelo ainda não está nele. Anote o IP.

As teclas aparecem no rodapé: `L` (log), `I` (instalar), `P` (credenciais) e
`R` (reiniciar).

1. **Instalar.** Aperte `I`, depois `1` ("install system, whole disk"),
   digite `replace` e dê Enter. A tela mostra
   `installed: bark system at lba ...`. Isso apaga só o disco SATA de 16 GB
   da VM.
2. **Credenciais.** Aperte `P` e defina o alias, o usuário e a senha. A imagem
   vem com usuário `worker` e senha `12345`; troque. A página deve mostrar
   `identity: persisted`. **Três senhas erradas travam esta página por
   60 s.**

### 2.6 Dar boot pelo disco instalado

```sh
qm stop $VMID
qm set $VMID --boot 'order=sata0;ide0'
qm start $VMID
```

Daqui em diante a VM dá boot no worker pelo próprio disco. A imagem fica no
`ide0` só como reserva. **Não pule este passo.** Enquanto a VM dava boot pela
imagem, o provisionamento (Parte 3) travou em todas as tentativas; desistimos
depois de 2 a 4 minutos em cada uma. Com boot pelo disco instalado, passou em
menos de um minuto.

Use **Stop**, não Shutdown. O worker ignora o pedido de desligamento por ACPI,
então o *Shutdown* do Proxmox só dá timeout. Desligamos sempre com `qm stop`, e
isso nunca deu problema.

### 2.7 Conferir pelo Mac

```sh
curl -s http://WORKER_IP:4780/api/status | python3 -c 'import sys,json; s=json.load(sys.stdin); print(s["alias"], "ready" if s["ready"] else "not ready", [r["name"] for r in s["requirements"] if not r["ok"]])'
```

O esperado é `<alias> not ready ['weights']`. Todas as outras checagens
passam, e o modelo chega na Parte 3.

**Fixe o IP.** Ele vem do DHCP e pode mudar; o nosso mudou. Reserve um IP no
roteador para o endereço MAC da VM (`qm config 4780 | grep net0`).

---

## Parte 3. Ligar o Mac ao worker

De volta ao Mac, na pasta da edição.

### 3.1 Credenciais

O endereço e o login ficam num único arquivo, fora de qualquer repositório,
com permissão 600. Crie com valores provisórios:

```sh
mkdir -p ~/.config/maned
[ -f ~/.config/maned/xlm.env ] || printf 'export XLM_USER=worker\nexport XLM_PASS=CHANGE_ME\nexport S1_WORKER_HOST=CHANGE_ME\n' > ~/.config/maned/xlm.env
chmod 600 ~/.config/maned/xlm.env
open -e ~/.config/maned/xlm.env
```

No editor, coloque o usuário e a senha que você definiu com `P` e o IP do
worker. Depois confira, sem mostrar nenhum valor:

```sh
. ~/.config/maned/xlm.env; for v in XLM_USER XLM_PASS S1_WORKER_HOST; do eval "x=\$$v"; { [ -n "$x" ] && [ "$x" != CHANGE_ME ]; } && echo "$v: set" || echo "$v: MISSING"; done; ls -l ~/.config/maned/xlm.env | cut -c1-10
```

O esperado são três linhas `set` e `-rw-------`. Nunca faça commit desse
arquivo nem coloque a senha num script. Os programas `.mnd` leem o arquivo com
`env()`, e o app Kotlin lê o arquivo sozinho.

### 3.2 O modelo (1,85 GB)

```sh
WITH_WEIGHTS=1 ./00_download.sh
```

Isso baixa o `work/xlmr-large.int32.dqt`, o modelo em inteiros exatos, e
confere o sha256. Leva alguns minutos, conforme a sua internet.

### 3.3 Enviar o modelo ao worker (provisionar)

```sh
. ~/.config/maned/xlm.env && maned-run 00_provision.mnd
```

As notas que aparecem primeiro são o levantamento feito pelo worker. Na nossa
VM apareceu `boot_from_disk true`, que é a configuração que funciona. A última
linha precisa ser `provision: PASS`. Em seguida o worker carrega o modelo e a
tela muda para `ready`.

Medido na nossa VM, com rede gigabit: sha256 em 10,4 s, gravação em 7,1 s e
carga do modelo em 36,3 s. O provisionamento é feito **uma vez por worker**. A
cada boot, o worker recarrega o modelo do próprio disco sozinho.

### 3.4 Uma frase pelo modelo

```sh
. ~/.config/maned/xlm.env && maned-run 00_embed_check.mnd > work/00_embed_check.log 2>&1 && tail -3 work/00_embed_check.log
```

O log termina com o nome do modelo e o tempo. Um embedding levou de 168 a
237 ms na nossa VM.

### 3.5 Ensinar alguma coisa

Um texto que a memória nunca viu:

```sh
cd consumers/kotlin
gradle run -q --args='"The building alarm is going off and smoke is coming from the server room." urgent later careful'
gradle run -q --args='"The building alarm is going off and smoke is coming from the server room." urgent later careful'
cd ../..
```

A primeira execução chama o professor. A saída mostra uma linha `xlm`,
`via xlm` ou `via memory:verified`, e `(recorded as ...)`, em algumas
centenas de ms (de 266 a 301 ms no nosso ambiente). A segunda responde
`via memory:known` em milissegundos (de 15 a 30 ms): a memória gravou o texto.

Se aparecer `HELD ... not learned`, o professor não estava seguro o
suficiente: o limite de aprendizado é o `S1_LEARN`, que por padrão vale 70. O
`--pending` lista esses textos e o `--resolve` confirma:
`gradle run -q --args='--pending'`.

Agora a interface do passo 1.6 aceita qualquer texto.

---

## Parte 4. Uso do dia a dia

```sh
# 1. ligar o worker
ssh root@PVE_IP qm start 4780

# 2. esperar ficar ready (a cada boot ele recarrega o modelo do disco; dê um ou dois minutos)
curl -s http://WORKER_IP:4780/api/status | python3 -c 'import sys,json; print("ready" if json.load(sys.stdin)["ready"] else "not ready")'

# 3. subir o app (pasta da edição)
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
(cd consumers/kotlin && gradle run -q --args='--serve 8808')     # http://127.0.0.1:8808

# 4. ao terminar, desligar o worker
ssh root@PVE_IP qm stop 4780
```

**Desligue a VM quando não estiver usando.** Mesmo parado, o worker mantém 3
das 4 vCPUs em 100%: os núcleos secundários ficam girando em espera.

---

## Parte 5. Problemas e soluções

| o que aparece | causa | solução |
|---|---|---|
| o build ou a execução do Gradle falha no JDK 17/21 | o binding precisa da API FFM do JDK 22+ | `export JAVA_HOME=$(/usr/libexec/java_home -v 22)` e rode de novo |
| `Inconsistent JVM Target Compatibility` (`compileJava` 26, `compileKotlin` 25) | JDK 26 ou mais novo; o Kotlin 2.3.21 gera no máximo JVM 25 | instale um JDK 22 a 25 e `export JAVA_HOME=$(/usr/libexec/java_home -v 22)` |
| `maned-run: command not found` | a pasta de instalação não está no `PATH` | adicione no `~/.zshrc` e abra um terminal novo |
| `cannot open 'work/...'` | comando rodado fora da pasta da edição | `cd` para `tutorials/system-one-kotlin` |
| `device::worker has no host field` | credenciais não carregadas naquele shell, ou ainda não há worker | `. ~/.config/maned/xlm.env` antes do `maned-run` (no caminho rápido é esperado para texto novo) |
| o worker não vê o disco / `NOT READY: disk` | tipo de máquina **q35** | recrie com o padrão **i440fx** (sem `--machine`) |
| o worker fica muito lento, o boot leva uns 70 s, o log mostra `TSC ~18 MHz` | o KVM reinjeta os ticks perdidos do PIT | `qm set 4780 --args '-global kvm-pit.lost_tick_policy=discard ...'`, depois pare e ligue a VM |
| timeouts de AHCI (`0x25`, `0x35`) ou `backup entry array write failed` ao instalar | cache de escrita do host no disco SATA | `cache=unsafe` no `sata0` |
| o provisionamento responde `409` ... `no GPT` | o disco nunca foi instalado | no console: `I`, `1`, `replace` (passo 2.5) |
| o provisionamento trava depois de `request path=/api/provision` | a VM deu boot pela imagem | boot pelo disco instalado: `--boot 'order=sata0;ide0'` (passo 2.6) |
| `No bootable device`, em loop | a ordem de boot aponta para um disco que não existe | `qm config 4780`: `ide0` anexado e `boot: order=sata0;ide0` |
| `E035 ... AUTH_FAILED: bad credentials` | o `xlm.env` não bate com a identidade do worker | compare com o usuário mostrado no `P` e corrija o arquivo. Variáveis já definidas no shell valem mais que o arquivo para o app Kotlin: abra um terminal novo ou rode `. ~/.config/maned/xlm.env` de novo |
| a página `P` mostra `locked` | três senhas erradas | espere 60 s |
| `E035 ... connect_failed` | VM desligada ou ainda dando boot, IP errado, ou o macOS bloqueando a conexão | `curl .../api/status`. Confira o IP na tela do worker. Veja a próxima linha |
| `connect_failed` pelo app enquanto o `curl` funciona | a privacidade de **Rede Local** do macOS bloqueia o `java` do Gradle | Ajustes do Sistema > Privacidade e Segurança > Rede Local: libere o **java** e rode `gradle --stop` |
| `E035 ... model not ready` | ainda não provisionado, ou carregando depois do boot | Parte 3.3, ou espere o `ready` |
| o *Shutdown* do Proxmox dá timeout | o worker ignora ACPI | use *Stop* / `qm stop 4780` |
| o servidor da interface encerra depois de um texto novo | um `maned-run` que falha (worker inacessível) encerra o app, por projeto, igual à linha de comando | ligue o worker e suba o app de novo |
| `Address already in use` na 8808 | outra interface já está rodando | pare a outra, ou use `--serve 8809` |
| o IP do worker mudou | DHCP | reserve o MAC da VM no roteador e atualize o `S1_WORKER_HOST` |
| `HELD low teacher confidence` | não é erro: o professor estava inseguro | `--pending`, `--resolve` |

### Comandos úteis no host Proxmox

```sh
qm config 4780                          # a configuração inteira da VM
qm status 4780
tail -f /root/maned-xlm/serial.log      # o log do kernel do worker
```

---

## Apêndice: configuração final da VM

`qm config 4780` no ambiente que funcionou. O endereço MAC e os nomes dos
volumes serão outros no seu.

```text
args: -serial file:/root/maned-xlm/serial.log -global kvm-pit.lost_tick_policy=discard
balloon: 0
bios: seabios
boot: order=sata0;ide0
cores: 4
cpu: host
ide0: local-lvm:vm-4780-disk-1,size=24M
memory: 8704
name: maned-xlm
net0: virtio=BC:24:11:B8:DB:D3,bridge=vmbr0
ostype: other
sata0: local-lvm:vm-4780-disk-0,cache=unsafe,size=16G
```

Os comandos da Parte 2 são esta configuração numa ordem limpa. Chegamos a ela
por tentativa e erro, e a tabela de problemas lista os desvios do caminho. Se
algum passo se comportar diferente no seu host, o log serial costuma dizer o
porquê.
