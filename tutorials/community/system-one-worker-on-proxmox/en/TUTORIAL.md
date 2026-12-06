# Tutorial: System One (Kotlin) with an XLM-RoBERTa worker on Proxmox

This guide rebuilds the setup from scratch in four parts:

1. **The Mac**: Kotlin toolchain, Maned, the project, and the first answers
   from the seeded memory. No worker is needed yet.
2. **The worker VM**: a Proxmox VM that boots the `maned-xlm` image and
   installs itself to its own disk.
3. **Connect the two**: credentials, the model (1.85 GB), provisioning, and
   the first text the system learns.
4. **Daily use**, then a **troubleshooting** table with every problem we hit.

Placeholders used below:

| placeholder | meaning |
|---|---|
| `PVE_IP` | the Proxmox host's IP address |
| `WORKER_IP` | the IP address the worker VM gets from DHCP (shown on its screen) |
| `4780` | the VM ID used here; any free ID works |

---

## 0. What you need

**On the Mac**
- macOS with Homebrew (<https://brew.sh>). Linux also works for the Mac side
  (the build picks the right engine library), but this guide was tested on
  macOS only.
- About 3 GB of free disk space, most of it for the model.

**On the Proxmox host**
- Proxmox VE with root shell access (SSH, or the web UI's *Shell*).
- An x86-64 CPU with **AVX2** (any Intel or AMD CPU from about 2013 on).
  Without AVX2 the worker still runs, about ten times slower.
- **8.5 GB of RAM** free for the VM and **16 GB** on a VM storage
  (`local-lvm` here).
- A bridge on your LAN (`vmbr0` here) where a router hands out addresses by
  DHCP.

**The network.** The Mac and the VM must reach each other: the worker
listens on TCP port **4780**.

---

## Part 1. The Mac: from zero to the first answers

### 1.1 Tools

```sh
brew install git gradle
```

**JDK 22.** The Kotlin binding calls the Maned engine through Java's Foreign
Function & Memory API, which became final in JDK 22. **JDK 17 or 21 is not
enough**, even though some of the project's text says 17+. Install a JDK 22
(we used OpenJDK 22.0.1; builds are on <https://jdk.java.net/archive/>, or
use any vendor's JDK 22) and check that macOS sees it:

```sh
/usr/libexec/java_home -V          # must list a 22.x entry
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
java -version                      # openjdk version "22.0.1" ...
```

`JAVA_HOME` only lasts for the current terminal. Repeat the `export` in every
new terminal, or add that line to `~/.zshrc`. If you add it, JDK 22 becomes
the default Java for everything you run.

**Use JDK 22 to 25, not 26 or newer (yet).** With JDK 26 the build stops with
`Inconsistent JVM Target Compatibility Between Java and Kotlin Tasks ... 'compileJava' (26)
and 'compileKotlin' (25)`: the project's Kotlin 2.3.21 targets at most JVM 25. If
`/usr/libexec/java_home -V` lists several JDKs, `-v 22` above already picks the right one.

**Maned** (the `maned-run` and `maned-serve` tools):

```sh
curl -fsSL https://fabianodicheti.github.io/maned/install.sh | sh
maned-run --version                # maned-run 0.4.3 (0.4.2 or newer works)
```

If you get `command not found`, the installer printed the folder it used. Add
that folder to the `PATH` in `~/.zshrc` and open a new terminal.

### 1.2 The project

```sh
cd ~/Documents
git clone https://github.com/FabianoDicheti/maned-lang-docs
cd maned-lang-docs/tutorials/system-one-kotlin
```

**Every command from here on runs in this folder**, which this guide calls
*the edition folder*, unless it starts with its own `cd`. The `.mnd` programs
name their files relative to it.

### 1.3 Build the Kotlin app

```sh
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
(cd consumers/kotlin && gradle build -q 2>&1 | tail -3)
```

No output means it worked. Gradle downloads `dev.maned:maned:0.4.3` from Maven
Central, and the build file picks the jar with the engine library for your OS
and CPU by itself.

### 1.4 Small downloads and the memory

The tokenizer model (5 MB) and the centering statistics (153 KB), both
checked against their sha256:

```sh
./00_download.sh
```

An empty memory, then the seed: 147 texts the worker already taught, in
English, Portuguese and German.

```sh
mkdir -p work/q/out work/ranges \
  && maned-run 00_init_memory.mnd > work/00_init_memory.log \
  && for f in memory.dqt memory.tsv labels.tsv descs.tsv labels_u.csv; do cp ../system-one-setup-agent/seed/$f work/; done \
  && wc -l work/memory.tsv
```

### 1.5 First answers (no worker)

```sh
cd consumers/kotlin
gradle run -q
gradle run -q --args='"Attention: the production server is down and customers cannot log in, please restart it now." urgent later careful'
cd ../..
```

The first command runs the demo: three lines, a choice, a yes/no and a score.
The second asks one question. Expect `via memory:known` and a few
milliseconds: the memory has seen these texts and answered without any model
or network.

A text the memory has **not** seen stops with
`device::worker has no host field`. That is the system asking for its
teacher, which Parts 2 and 3 provide.

### 1.6 The browser UI

```sh
(cd consumers/kotlin && gradle run -q --args='--serve 8808')
```

Open <http://127.0.0.1:8808>. Ctrl+C stops it. Seeded texts you can paste:

- `Our monthly newsletter is out, with team photos from the summer picnic.` → later
- `Please review the attached contract amendment, clause 7 changes the liability cap.` → careful

---

## Part 2. The worker VM on Proxmox

All commands in this part run **on the Proxmox host** as root.

### 2.1 Shell access

From the Mac, create a key once if you do not have one, then copy it to the
host:

```sh
ssh-keygen -t ed25519            # only if ~/.ssh/id_ed25519 does not exist
ssh-copy-id root@PVE_IP          # asks for the Proxmox root password once
ssh root@PVE_IP                  # from now on, no password
```

The web UI's *Shell* (select the node, then *Shell*) works too.

### 2.2 Download and check the image

```sh
mkdir -p /root/maned-xlm && cd /root/maned-xlm
curl -fLO https://github.com/FabianoDicheti/maned/releases/latest/download/maned-xlm-usb.img
curl -fLO https://github.com/FabianoDicheti/maned/releases/latest/download/SHA256SUMS
grep ' maned-xlm-usb.img$' SHA256SUMS | sha256sum -c      # must print: maned-xlm-usb.img: OK
```

The image is 24 MB. The plain `bark-usb.img` on the same release page is a
different product and cannot run System One.

### 2.3 Create the VM

```sh
VMID=4780
qm create $VMID --name maned-xlm \
  --memory 8704 --balloon 0 --cores 4 --cpu host \
  --bios seabios --ostype other \
  --net0 virtio,bridge=vmbr0 \
  --sata0 local-lvm:16,cache=unsafe
```

Each setting matters:

| setting | why |
|---|---|
| no `--machine` (default **i440fx**) | with **q35**, the worker found the chipset's built-in, empty SATA controller first and never saw the disk |
| `--memory 8704 --balloon 0` | the worker needs 5078 MiB of RAM **above 4 GiB**. On i440fx, 8704 MB puts 5632 MiB there. Ballooning is off because the guest has no balloon driver |
| `--cpu host` | passes AVX2 to the guest. Proxmox's default CPU model hides it |
| `--bios seabios` | the worker image and the disk install are legacy boot |
| `--net0 virtio` | the worker has a virtio-net driver |
| `--sata0 ...,cache=unsafe` | the worker drives SATA (AHCI) and NVMe disks. SeaBIOS cannot boot NVMe, so use SATA. Without `cache=unsafe`, the install failed with AHCI timeouts |

### 2.4 Attach the image and the timer fix

```sh
qm disk import $VMID /root/maned-xlm/maned-xlm-usb.img local-lvm
qm config $VMID | grep unused          # e.g. unused0: local-lvm:vm-4780-disk-1
qm set $VMID --ide0 local-lvm:vm-$VMID-disk-1 --boot order=ide0
qm set $VMID --args '-global kvm-pit.lost_tick_policy=discard -serial file:/root/maned-xlm/serial.log'
```

- Use the exact volume that the `unused0` line shows in the `--ide0` value.
- The image goes on **IDE**: SeaBIOS boots it, and it stays out of the
  worker's disk list, so the install in 2.5 can only pick the SATA disk.
- **`kvm-pit.lost_tick_policy=discard` is required.** Without it, KVM
  re-injects missed timer ticks. The worker then measures its CPU clock (TSC)
  at about 18 MHz instead of about 3000 MHz, booting took 70 s, and every
  timeout misbehaved.
- `-serial file:...` writes the worker's kernel log to the host. It is
  optional, but it is how every problem in this guide was diagnosed
  (`tail -f /root/maned-xlm/serial.log`).

### 2.5 First boot: install to the disk and set the credentials

```sh
qm start $VMID
```

In the Proxmox web UI, open the VM's **Console** and click inside it so it
receives the keyboard. The worker screen shows its name, the CPU tier (`avx2`),
the RAM, **the IP address** and `NOT READY: weights`. That last line is
correct: the model is not on it yet. Write down the IP.

The keys are listed at the bottom: `L` (log), `I` (install), `P` (credentials)
and `R` (reboot).

1. **Install.** Press `I`, then `1` ("install system, whole disk"), type
   `replace` and press Enter. The screen reports
   `installed: bark system at lba ...`. This erases only the VM's 16 GB SATA
   disk.
2. **Credentials.** Press `P` and set the alias, user and password. The image
   ships with user `worker` and password `12345`; change them. The page should
   say `identity: persisted`. **Three wrong passwords lock this page for
   60 s.**

### 2.6 Boot from the installed disk

```sh
qm stop $VMID
qm set $VMID --boot 'order=sata0;ide0'
qm start $VMID
```

From now on the VM boots the worker from its own disk. The image stays on
`ide0` only as a fallback. **Do not skip this step.** While the VM booted from
the image, provisioning (Part 3) stalled in every attempt; we gave up after 2
to 4 minutes each time. Booted from the installed disk, it passed in under a
minute.

Use **Stop**, not Shutdown. The worker ignores ACPI shutdown requests, so
*Shutdown* in Proxmox only times out. We always turned it off with `qm stop`,
and it never caused a problem.

### 2.7 Check it from the Mac

```sh
curl -s http://WORKER_IP:4780/api/status | python3 -c 'import sys,json; s=json.load(sys.stdin); print(s["alias"], "ready" if s["ready"] else "not ready", [r["name"] for r in s["requirements"] if not r["ok"]])'
```

Expected: `<alias> not ready ['weights']`. Every other check passes, and the
model arrives in Part 3.

**Fix the IP.** It comes from DHCP and can change; ours did. Reserve it in
your router for the VM's MAC address (`qm config 4780 | grep net0`).

---

## Part 3. Connect the Mac to the worker

Back on the Mac, in the edition folder.

### 3.1 Credentials

The address and login live in one file, outside every repository, with mode
600. Create it with placeholders:

```sh
mkdir -p ~/.config/maned
[ -f ~/.config/maned/xlm.env ] || printf 'export XLM_USER=worker\nexport XLM_PASS=CHANGE_ME\nexport S1_WORKER_HOST=CHANGE_ME\n' > ~/.config/maned/xlm.env
chmod 600 ~/.config/maned/xlm.env
open -e ~/.config/maned/xlm.env
```

In the editor, set the user and password you chose with `P`, and the worker's
IP. Then check, without printing any value:

```sh
. ~/.config/maned/xlm.env; for v in XLM_USER XLM_PASS S1_WORKER_HOST; do eval "x=\$$v"; { [ -n "$x" ] && [ "$x" != CHANGE_ME ]; } && echo "$v: set" || echo "$v: MISSING"; done; ls -l ~/.config/maned/xlm.env | cut -c1-10
```

Expect three `set` lines and `-rw-------`. Never commit this file and never
put the password in a script. The `.mnd` programs read it with `env()`, and
the Kotlin app reads the file by itself.

### 3.2 The model (1.85 GB)

```sh
WITH_WEIGHTS=1 ./00_download.sh
```

This downloads `work/xlmr-large.int32.dqt`, the model as exact integers, and
checks its sha256. It takes a few minutes, depending on your connection.

### 3.3 Provision the worker

```sh
. ~/.config/maned/xlm.env && maned-run 00_provision.mnd
```

The notes printed first are the worker's survey. On our VM it showed
`boot_from_disk true`, which is the configuration that works. The last line
must be `provision: PASS`. The worker then loads the model and its screen
turns to `ready`.

Measured on our VM over gigabit Ethernet: sha256 10.4 s, write 7.1 s, model
load 36.3 s. Provisioning happens **once per worker**. After every boot, the
worker reloads the model from its disk by itself.

### 3.4 One sentence through the model

```sh
. ~/.config/maned/xlm.env && maned-run 00_embed_check.mnd > work/00_embed_check.log 2>&1 && tail -3 work/00_embed_check.log
```

The log ends with the model name and the time. An embedding took 168 to
237 ms on our VM.

### 3.5 Teach it something

A text the memory has never seen:

```sh
cd consumers/kotlin
gradle run -q --args='"The building alarm is going off and smoke is coming from the server room." urgent later careful'
gradle run -q --args='"The building alarm is going off and smoke is coming from the server room." urgent later careful'
cd ../..
```

The first run calls the teacher. The transcript shows an `xlm` line,
`via xlm` or `via memory:verified`, and `(recorded as ...)`, in a few hundred
ms (266 to 301 ms on our setup). The second run answers `via memory:known` in
milliseconds (15 to 30 ms): the memory recorded the text.

If the line says `HELD ... not learned`, the teacher was not sure enough
(the learning gate `S1_LEARN`, default 70). `--pending` lists those texts and
`--resolve` confirms them:
`gradle run -q --args='--pending'`.

The browser UI from 1.6 now handles any text.

---

## Part 4. Daily use

```sh
# 1. start the worker
ssh root@PVE_IP qm start 4780

# 2. wait until it is ready (at every boot it reloads the model from its disk; give it a minute or two)
curl -s http://WORKER_IP:4780/api/status | python3 -c 'import sys,json; print("ready" if json.load(sys.stdin)["ready"] else "not ready")'

# 3. run the app (edition folder)
export JAVA_HOME=$(/usr/libexec/java_home -v 22)
(cd consumers/kotlin && gradle run -q --args='--serve 8808')     # http://127.0.0.1:8808

# 4. when done, stop the worker
ssh root@PVE_IP qm stop 4780
```

**Stop the VM when you are not using it.** Even idle, the worker keeps 3 of its
4 vCPUs at 100%: its secondary cores spin while they wait for work.

---

## Part 5. Troubleshooting

| what you see | cause | fix |
|---|---|---|
| Gradle build or run fails on JDK 17/21 | the binding needs the FFM API of JDK 22+ | `export JAVA_HOME=$(/usr/libexec/java_home -v 22)` and rerun |
| `Inconsistent JVM Target Compatibility` (`compileJava` 26, `compileKotlin` 25) | JDK 26 or newer; Kotlin 2.3.21 targets at most JVM 25 | install a JDK 22-25 and `export JAVA_HOME=$(/usr/libexec/java_home -v 22)` |
| `maned-run: command not found` | the install folder is not on the `PATH` | add it in `~/.zshrc`, open a new terminal |
| `cannot open 'work/...'` | command run outside the edition folder | `cd` into `tutorials/system-one-kotlin` |
| `device::worker has no host field` | credentials not loaded in that shell, or no worker yet | `. ~/.config/maned/xlm.env` before `maned-run` (expected on the quick path for unseen text) |
| the worker does not see the disk / `NOT READY: disk` | machine type **q35** | recreate with the default **i440fx** (no `--machine`) |
| the worker is very slow, the boot takes about 70 s, the log shows `TSC ~18 MHz` | KVM re-injects lost PIT ticks | `qm set 4780 --args '-global kvm-pit.lost_tick_policy=discard ...'`, then stop and start the VM |
| AHCI timeouts (`0x25`, `0x35`) or `backup entry array write failed` while installing | host write caching on the SATA disk | `cache=unsafe` on `sata0` |
| provisioning answers `409` ... `no GPT` | the disk was never installed | console: `I`, `1`, `replace` (step 2.5) |
| provisioning stalls after `request path=/api/provision` | the VM booted from the image | boot from the installed disk: `--boot 'order=sata0;ide0'` (step 2.6) |
| `No bootable device`, in a loop | the boot order points at a missing disk | `qm config 4780`: `ide0` attached and `boot: order=sata0;ide0` |
| `E035 ... AUTH_FAILED: bad credentials` | `xlm.env` does not match the worker's identity | compare with the user shown on `P`, fix the file. Variables already set in the shell override the file for the Kotlin app: open a new terminal or re-run `. ~/.config/maned/xlm.env` |
| `P` page shows `locked` | three wrong passwords | wait 60 s |
| `E035 ... connect_failed` | VM off or still booting, wrong IP, or macOS blocking the connection | `curl .../api/status`. Check the IP on the worker screen. See the next row |
| `connect_failed` from the app while `curl` works | macOS **Local Network** privacy blocks the Gradle daemon's `java` | System Settings > Privacy & Security > Local Network: allow **java**, then `gradle --stop` |
| `E035 ... model not ready` | not provisioned yet, or still loading after boot | Part 3.3, or wait for `ready` |
| Proxmox *Shutdown* times out | the worker ignores ACPI | use *Stop* / `qm stop 4780` |
| the UI server exits after a new text | a failed `maned-run` (worker unreachable) ends the app by design, like the CLI | start the worker, then restart the app |
| `Address already in use` on 8808 | another UI is running | stop it, or `--serve 8809` |
| the worker's IP changed | DHCP | reserve the VM's MAC in the router, update `S1_WORKER_HOST` |
| `HELD low teacher confidence` | not an error: the teacher was unsure | `--pending`, `--resolve` |

### Useful commands on the Proxmox host

```sh
qm config 4780                          # the whole VM configuration
qm status 4780
tail -f /root/maned-xlm/serial.log      # the worker's kernel log
```

---

## Appendix: final VM configuration

`qm config 4780` on the working setup. The MAC address and volume names will
differ on yours.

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

The commands in Part 2 are this configuration in a clean order. We reached it
by trial and error, and the troubleshooting table lists the detours. If a step
behaves differently on your host, the serial log usually says why.
