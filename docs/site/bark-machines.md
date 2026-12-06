# Bark machines

A **Bark machine** is an ordinary x86-64 computer that has stopped being a
computer and become a compute worker. There is no Linux underneath, no
hypervisor, no shell and no ssh: Bark boots from a USB stick or an internal
disk and *is* the machine. You send it tensor programs over HTTP; it runs them
and sends results back.

This page takes you from nothing to "my `.mnd` script just ran on that
laptop". It assumes nothing about the machine except that it is x86-64 and
you are allowed to reformat it. For the case for doing this at all, read
[The kernel](kernel.html) first.

## Download the image

Every release publishes the worker image next to the toolchain:

```sh
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/latest/download/bark-usb.img
```

Verify it against the release manifest before writing it anywhere:

```sh
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/latest/download/SHA256SUMS
shasum -a 256 -c SHA256SUMS --ignore-missing     # macOS
sha256sum -c SHA256SUMS --ignore-missing         # Linux
```

The published image is built in **setup mode**: it carries no credentials,
and the machine asks for its own alias, user and password at first boot —
so a downloaded stick is safe to hand to anyone.

![Four steps: download the image, write it to a USB stick, boot the machine, and it serves jobs](assets/img/stick.png "The whole setup is the stick: download, write, boot, done.")

## What Bark is

- A **bare-metal x86-64 compute worker**: the whole machine becomes a tensor
  executor with its own network stack — no operating system underneath.
- It boots in roughly **30 ms**.
- It speaks one protocol on two ports: **HTTP on 4780** for jobs, **UDP on 4781** for discovery.

```text
your laptop                          the machine running Bark
───────────                          ────────────────────────
maned-run  ──HTTP/TCP──►        USB Ethernet ─► job queue
  .mnd file                                          │
  compiled and                                tensor executor
  sent as a job                                      │
            ◄──results──                         results
```

And what it is **not**, because these shape everything below:

- **No operating system to log into.** The VGA screen and four keyboard keys are the entire local interface.
- **No remote install and no remote reconfiguration.** Provisioning happens at the machine, with a keyboard.
- **No wireless.** Networking is a USB Ethernet adapter or (under QEMU) a PCI RTL8139. A WiFi-only laptop cannot be a worker without a dongle.
- **No USB keyboard support.** Only a keyboard the firmware presents as PS/2 works. A built-in laptop keyboard normally qualifies; a plugged-in USB keyboard does not.

## How it works

**Boot.** The system loads into RAM, and after that the boot medium is never
touched again. Pull the stick out if you like — the worker keeps running.

**Identity.** Every worker has an `alias`, a `user` and a `pass`. They come
from three sources, in this order of precedence: credentials baked into the
image, an on-disk record written by a disk install, then an interactive
prompt. The on-disk record wins over the stick, which is exactly what makes a
disk-installed machine keep its own credentials no matter which stick you
boot.

**Serving.** Jobs are asynchronous: submit, poll, fetch. Up to **four**
queued, results read-once with a 300-second expiry. The status endpoint
answers in under a second even in the middle of a long matrix multiplication.

**Computing.** Tensors are 32-bit integers, and arithmetic wraps mod 2³²
deliberately — the same rule on every machine — so results are bit-exact and
reproducible however the work is split across cores or workers.

## What you need

| | Why |
|---|---|
| The `bark-usb.img` file | Downloaded and checksum-verified as above. It boots BIOS/CSM **and** UEFI firmware — one hybrid image, no variants to choose between. |
| A USB stick | Anything that fits the image. Its previous contents are gone. |
| The target machine | x86-64, with a keyboard the firmware presents as PS/2. Laptops usually qualify; a desktop with only USB ports for the keyboard may not. |
| **A USB Ethernet adapter** | Not optional on real hardware. An RTL8153-class adapter presenting CDC-ECM is the tested one. |
| A cable and a port that gives out DHCP leases | Without a lease the worker runs but nothing finds it. |
| A camera or phone | See [Reading the screen](#first-boot-reading-the-screen) — the on-screen log keeps 20 lines and there is no scrollback. |

## Write the image to a stick

**macOS** — find the disk, unmount it, write to the *raw* device (`rdiskN` is
far faster than `diskN`):

```sh
diskutil list
diskutil unmountDisk /dev/diskN
sudo dd if=bark-usb.img of=/dev/rdiskN bs=4m conv=fsync
```

**Linux**:

```sh
lsblk
sudo umount /dev/sdX*        # any auto-mounted partitions
sudo dd if=bark-usb.img of=/dev/sdX bs=4M conv=fsync status=progress
```

Check `N` / `X` twice. `dd` will happily overwrite the wrong disk.

**If your image has baked credentials, treat the stick as a written-down
password.** The downloaded release image is setup-mode and carries none — but
an image somebody built *for* a specific machine stores that worker's
password in readable form on the stick, and anyone who mounts it on any
computer can read it. Do not lend such a stick to someone you would not give
the credentials to, and do not leave one in a machine you walk away from.

## Firmware settings, before you boot

Settle these in the firmware setup screen first. Each one can cost you a trip.

| Setting | Value | Why |
|---|---|---|
| Secure Boot | **off** | The boot loader and system are unsigned. |
| SATA mode | **AHCI**, not RAID / Intel RST | In RST mode the disk controller is invisible to Bark, and the machine boots with **no disk at all** — no persistence, no install target. |
| Boot order | **USB first** | Then inserting the stick is always the escape hatch on a machine whose disk install is broken. It costs nothing and there is no in-band way to recover a machine that prefers a broken internal disk. |
| CSM / legacy boot | on, if the machine offers it | UEFI works and is bench-verified, but CSM is the path with hardware miles on it. |

⚠ **Switching an installed Windows from RST to AHCI makes that Windows
unbootable.** If this machine is meant to demonstrate that removing Bark
restores its original system, decide that before touching the SATA mode.

## First boot: reading the screen

Insert the stick, power on, and Bark paints a status faceplate:

```text
┌─[ IDENTITY ]──────────────────┬─[ RESOURCES ]──────────────────┐
│ alias    rex                  │ heap    ▓▓▓░░░░░░░  28%        │
│ user     maned                │ memory  ▓░░░░░░░░░  11%        │
│ ip       10.0.0.21            │                                │
│ status   READY                │ NODE ──────────────────────    │
│                               │ cpu     Intel(R) Core(TM) ...  │
│                               │         2.60 GHz · 4 cpus      │
├─[ OPERATIONS ]────────────────┴────────────────────────────────┤
│ matmul add sub mul div relu transpose scalar_mul ...           │
├────────────────────────────────────────────────────────────────┤
│ [R] reboot   [P] setup   [I] disk   [L] log      4780 · 4781   │
└────────────────────────────────────────────────────────────────┘
```

(A sketch of the layout, with placeholder values — the panels, the field
names and the footer are what the worker actually draws.)

This is the same page on a real worker, a few seconds after its first boot:

![The Bark status page: identity panel with alias bark, user maned, ip 10.10.10.10 dhcp, status READY; resources panel with heap and memory bars, cpu Intel Core 7 240H, 4 cpus, avx2, 1.9 GiB, disk SATA (AHCI), boot usb; four idle job slots; the last log lines; the key footer](assets/img/screens/bark/status.png "A worker seven seconds after boot: identity on the left, the machine on the right, the four job slots and the newest log lines below.")

Read it top to bottom:

| Field | On this boot | What it tells you |
|---|---|---|
| `ip` | `10.10.10.10 dhcp` | The lease it got. `fallback` instead of `dhcp` means no lease, so nothing will find it. |
| `nic` | `no xHCI` | No USB host controller was found, so there is no USB adapter. On this virtual machine the network is the PCI RTL8139 instead. |
| `net` | `rx 5 tx 5 frames` | Frames in and out since boot. If `rx` stays at 0, the cable or the switch port is dead. |
| `uptime` | `0m07s · !0 ?0 cc0 ep0 a0` | The uptime, then the network health flags. The footer is the legend: `!` halts, `?` drops, `cc 1=ok`, `ep 1=run`, `a` tx asked. |
| `cpu`, `clock` | `4 cpus · avx2` | What the kernels will use. `avx2` (or `avx512`) selects the wide matrix path. |
| `disk` | `SATA (AHCI) · boot: usb` | The disk it can persist to, and where this boot came from. |
| `slot 1-4` | `-` | The four job slots. A running job shows its op and progress here. |

`status` reads `READY` or `SERVING (n)`. The two numbers in the footer are the
HTTP and discovery ports.

### Press `[L]` first

`[L]` toggles between the status page and the kernel log. It changes nothing and
touches no disk, which makes it a zero-risk proof that the keyboard is being
read — **before** you confirm anything destructive. If `[L]` does not page, stop:
the keyboard is not delivering keys, and no confirmation word you type later
will register either.

**Then photograph the log page immediately.** The ring holds **20 lines** and
there is no scrollback. Once the network comes up, DHCP, ARP and HTTP traffic
push the boot lines out within seconds. The page header tells you whether you
were fast enough: `20 of 20 lines kept` means it has already wrapped and the
boot-time lines are gone for the life of this boot.

![The Bark kernel log page: 20 of 20 lines kept; HTTP-LISTEN PASS, the auth identity line, DISCOVERY-LISTEN PASS, the smoke tests serial, pmm, kheap, exceptions and timer all PASS, SMOKE PASS, the boot report of about 2.5 s from the internal disk, BOOT-COMPLETE, then the first HTTP request for /api/status](assets/img/screens/bark/log-disk-boot.png "The log page, ten seconds after a boot from the internal disk. The header already says 20 of 20 lines kept: the disk and DHCP lines have scrolled away.")

The header in this capture already reads `20 of 20 lines kept`, ten seconds
after power-on: the disk and DHCP lines are gone, and only the tail of the boot
is left. What survives is still worth reading:

- `[smoke] ... PASS` and `SMOKE: PASS`: the kernel's self-tests of the serial port, physical and heap allocators, exceptions and timer.
- `[boot] report: boot ~2529 ms ... boot source internal disk`: how long this boot took and where it came from.
- `BOOT-COMPLETE`, then `request path=/api/status`: the worker is up, and the first thing that reached it was a coordinator asking what it can do.

On a virtual machine there is a better option than a camera: the serial port
carries the full log, as the header says (see [Bark in a virtual
machine](#bark-in-a-virtual-machine-proxmox)).

### The four keys

| Key | Does | Notes |
|---|---|---|
| `[L]` | status ⇄ kernel log | Zero risk. The keyboard proof. |
| `[R]` | reboot | Confirmed by typing the word `reboot`. |
| `[P]` | change alias / user / password | Dims to `locked` for 60 s after three wrong passwords. |
| `[I]` | install to disk / update / remove | Dims when there is no disk to install to. |

All four are non-blocking page states — the worker keeps serving jobs while you
are on any of them. Key dispatch is page-scoped: inside `[I]`, `[P]` or `[R]`
every key is text, so `[L]` will not page away in the middle of a confirmation
word. Back out first to read the log.

### A healthy boot

Good signs, in order — disk first, then whichever NIC this machine has:

```text
PCI-AHCI: FOUND → AHCI-DISK: <model> <n> sectors → BOOTDISK: <i>/<n> <reason>
→ IDENT-DISK: LOADED (or CMDLINE)
→ PCI-XHCI: FOUND → XHCI: PASS → USB-ENUM: … → USB-CONFIG: cfg=2 ecm-nic
→ USB-NIC: UP <mac> → USB-NIC-TX: PASS
→ DHCP: PASS → ARP-RESOLVE: PASS → HTTP-LISTEN: PASS → DISCOVERY-LISTEN: PASS
→ BOOT-COMPLETE
```

Two lines people misread on real hardware:

- **`LINK: PASS` never appears** on a USB-dongle machine. That line belongs to the PCI RTL8139 path, which is the QEMU one. Judge the network by `USB-NIC-TX: PASS` and `DHCP: PASS` instead.
- **`PCI-RTL8139: NOT-FOUND` is expected.** A laptop has no RTL8139. It is not a failure and needs no action.

`DHCP: FALLBACK` instead of `PASS` means no lease was offered: the worker still
runs, on a static fallback address, but nothing on your network will find it.
Check the cable and the switch port.

## Setting the machine's identity

The downloaded release image is built in setup mode: the machine asks for its
alias, user and password at first boot — nothing was baked in, and that is the
safest kind of image to receive from anyone.

![The Bark setup prompt: the header "Bark worker setup (empty keeps current)" and the first question, alias [bark], with the cursor waiting; the maned wolf mark drawn in ASCII on the right](assets/img/screens/bark/setup.png "The first thing a setup-mode image shows. Enter on an empty line keeps the value in brackets.")

There are three questions, in this order, each answered with Enter:

| Prompt | Example answer | Notes |
|---|---|---|
| `alias [bark]:` | Enter | The name `maned-run devices` lists and a `device::` block refers to. Empty keeps `bark`. |
| `username` | `maned` | The user a coordinator logs in as. |
| `password` | your password | Not echoed. This is the `pass` of the `device::` block, which is best given as `env("BARK_PASS")`. |

The worker then goes straight to the status page. The identity is in RAM until
you [install to disk](#stick-or-disk), which is the step that makes it survive a
reboot.

Otherwise the image's credentials are in force, and you should change them at
the machine with `[P]`. Three wrong attempts at the current password lock the
key for 60 seconds.

**A password you set with `[P]` only survives a reboot if the machine has a disk
install** — otherwise the identity lives in RAM and the stick's credentials come
back on the next boot. That is the first reason to install to disk.

If a machine's stored password is ever lost, the recovery is a stick whose
command line carries the bare token `nodisk`: it ignores the on-disk identity
for that one boot so you can `[P]` a new one. That stick has to be built in
advance — the boot menu has a zero timeout and there is no boot prompt to
type it at.

## Stick or disk?

A worker running from the stick is a complete worker. Installing to disk buys
three things:

| | From the stick | Installed to disk |
|---|---|---|
| Credentials set with `[P]` | lost on reboot | persist |
| Boots without the stick | no | yes |
| Survives a power cut unattended | no | yes — comes back a worker with nobody present |

For a machine that lives on a shelf and serves jobs, install it. For trying Bark
out on a laptop you want back, run from the stick and take it with you.

### What the `[I]` page shows

The page surveys the disk when you enter it, and again after every action, so it
is the one piece of state that is still true an hour later:

```text
disk       <model> · <N> MiB · boot: usb|disk
table      GPT · N partitions   |   no GPT · unpartitioned or MBR
bark       not installed | identity partition only | system installed
installed  <version> or -
this stick <version> or "carries no system to install"
```

Record this block before you act. It names the disk model, or gives the reason
there is none.

![The Bark DISK page on an empty disk: QEMU HARDDISK, 1024 MiB, boot usb; table no GPT, unpartitioned or MBR; bark not installed; this stick with its build stamp; option 1 install system whole disk, removes 0 partitions; options 2 and 3 dimmed because the disk has no GPT](assets/img/screens/bark/disk-empty.png "A blank disk: only the whole-disk install is offered, and the page says it will orphan 0 partitions.")

On this blank disk, `[2]` and `[3]` are dimmed with the reason under each (`the
disk has no GPT`), and `[1]` states exactly what it will cost: `removes 0
partitions`. On a disk with an operating system on it, that number is the line to
read twice.

### The options, and their confirmation words

Each action has **its own word**, so muscle-memory typing of one word cannot
confirm a different action. On a disk with no Bark on it:

| | Option | Word | What it does |
|---|---|---|---|
| `[1]` | install system — whole disk | `replace` | Writes Bark's own partition table. Existing partitions become unreachable. |
| `[2]` | install system — free space | `install` | Claims only unallocated space. Existing partitions are preserved, and `remove` later restores the previous boot code. |
| `[3]` | identity only — free space | `identity` | 1 MiB for credentials. The machine keeps booting from the stick. |

On a disk that already carries Bark, the same two keys mean `update` (write this
stick's system over the installed one, leaving credentials and the partition
table untouched) and `remove`.

Three behaviours worth knowing:

- **The word "erase" never appears on this page**, by rule. If you see it, that is a defect worth reporting.
- **Anything unoffered backs out.** On the menu, any key that is not a live option returns to the status page. That is the cancel.
- **On a confirmation, Enter on anything but the exact word cancels.**

Free-space install needs a GPT disk — an MBR disk has no table to add to, so
`[2]` and `[3]` are dimmed and only the whole-disk install is offered. Bark
never shrinks, moves or resizes an existing partition: it claims space that is
already free, or nothing. Make room with the other system's own tools first.

### After the install

Typing `replace` and Enter returns to the status page, and the log says what was
written:

![The status page after a whole-disk install: the log lines show the BARK ESP written at lba 71680 to 79871, the bark system installed, the identity partition 2, identity saved to disk, and the screen line disk whole-disk system install](assets/img/screens/bark/install-log.png "The install, as the log reports it: the boot partition, the system, then the identity partition and the credentials saved into it.")

1. `[I]` again. `bark` must read `system installed` with **no** `NOT bootable` clause. If that clause is there, the install died between its two commit points — **re-running the install is the designed repair**, not a workaround.
2. Remove the stick and power-cycle. Pick the internal disk in the firmware boot menu if it does not come up on its own.
3. The status page should show `boot: disk`, and the log `IDENT-DISK: LOADED`.

What step 1 looks like when it is right:

![The DISK page after the install: GPT, bark system installed, installed and this stick carry the same build stamp; option 1 is now update system, already this build; option 2 is remove, which scrubs the stored credentials and drops the bark partitions](assets/img/screens/bark/disk-installed.png "The same disk after the install. The two keys now mean update and remove.")

NVMe is honest but two-sided: persistence and install work, but *booting* also
needs the firmware to expose the namespace, and some BIOS/CSM machines do not.
**Install, then verify by booting once.** A namespace with 4096-byte sectors is
reported and then refused by name; the machine still boots, using the stick's
identity, but it cannot be an install target.

## Bark in a virtual machine (Proxmox)

No spare laptop? The same `bark-usb.img` boots in a virtual machine, and
everything on this page applies to it: setup mode, the four keys, the disk
install. This section is a complete run on Proxmox VE 9, with every command used.
The same `qemu-system-x86_64` flags work without Proxmox.

What the virtual machine must offer, because Bark has drivers for nothing else:

| Device | Setting | Why |
|---|---|---|
| Network card | **`rtl8139`** | The only PCI NIC Bark drives. `virtio` and `e1000` boot, but with no network. |
| Firmware | **SeaBIOS** | The BIOS path, the one with the most miles. OVMF also works. |
| Install disk | **SATA** | Bark sees AHCI disks. The image itself goes on IDE, which the BIOS boots from and Bark ignores, so the two never get confused. |
| Keyboard | the default | QEMU's keyboard is PS/2, which is what Bark reads. The Proxmox web console works for typing. |

### 1. Get the image onto the Proxmox host

On the Proxmox shell, exactly as in [Download the image](#download-the-image):

```sh
mkdir -p /root/bark && cd /root/bark
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/latest/download/bark-usb.img
curl -fsSLO https://github.com/FabianoDicheti/maned/releases/latest/download/SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
```

```text
bark-usb.img: OK
```

### 2. Create the machine

```sh
qm create 100 --name bark --ostype other --bios seabios --cpu host \
  --cores 4 --memory 2048 --balloon 0 \
  --net0 rtl8139,bridge=vmbr0 --vga std --serial0 socket --onboot 1 \
  --ide0 local-lvm:0,import-from=/root/bark/bark-usb.img \
  --sata0 local-lvm:1 \
  --boot order=ide0
qm start 100
```

- `--cpu host` passes the real CPU flags through, so the worker picks its `avx2` or `avx512` kernels. With the default `kvm64` model it falls back to the plain ones.
- `--ide0 ...import-from=` turns the image into the VM's "USB stick". `--sata0 local-lvm:1` is an empty 1 GiB disk for the install. Bark needs about 40 MiB of it.
- `--serial0 socket` gives you the full kernel log, which the 20-line screen cannot (see [step 5](#5-read-the-full-log-from-the-serial-port)).
- `--memory 2048` is plenty: a worker's heap is a few hundred MiB.

### 3. Network: one bridge, one lease

Bark needs a DHCP lease and a coordinator that can reach port 4780.

**If the Proxmox host sits on your LAN** (the usual case), `bridge=vmbr0` above is
all it takes: the worker gets a lease from your router like any other machine,
and `maned-run devices` finds it by broadcast.

**If the Proxmox host is itself behind NAT** (a nested lab, a cloud VM), give Bark
a private bridge with its own DHCP and forward the two ports in. Append this to
`/etc/network/interfaces`:

```text
auto vmbr1
iface vmbr1 inet static
	address 10.10.10.1/24
	bridge-ports none
	bridge-stp off
	bridge-fd 0
	post-up   echo 1 > /proc/sys/net/ipv4/ip_forward
	post-up   iptables -t nat -A POSTROUTING -s 10.10.10.0/24 -o vmbr0 -j MASQUERADE
	post-up   iptables -t nat -A PREROUTING -i vmbr0 -p tcp --dport 4780 -j DNAT --to 10.10.10.10:4780
	post-up   iptables -t nat -A PREROUTING -i vmbr0 -p udp --dport 4781 -j DNAT --to 10.10.10.10:4781
```

Serve the lease with dnsmasq, pinning the worker's MAC to the address the
forwards point at, in `/etc/dnsmasq.d/bark.conf`:

```text
port=0
interface=vmbr1
bind-interfaces
dhcp-range=10.10.10.50,10.10.10.99,12h
dhcp-host=BC:24:11:BA:4C:01,10.10.10.10
dhcp-option=option:router,10.10.10.1
```

```sh
apt-get install -y dnsmasq      # see the note below if this fails with 401
ifreload -a && systemctl enable --now dnsmasq
qm set 100 --net0 rtl8139=BC:24:11:BA:4C:01,bridge=vmbr1
```

`port=0` turns off dnsmasq's DNS server, so it doesn't collide with anything
on port 53.

A Proxmox host without a subscription answers `apt-get` with `401 Unauthorized`
from `enterprise.proxmox.com`. Add `Enabled: no` to
`/etc/apt/sources.list.d/pve-enterprise.sources` and `ceph.sources`, and create
`/etc/apt/sources.list.d/proxmox.sources`:

```text
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
```

Whatever sits in front of the Proxmox host has to forward **TCP 4780** too. Forward
**UDP 4781** as well, or `maned-run devices` will not see the worker: jobs still
work when you name the address, but discovery does not.

### 4. Setup, install, boot from disk

Open the VM's console in the Proxmox web UI (or attach any VNC client) and go
through the same steps as on a laptop:

1. Answer the three [setup prompts](#setting-the-machines-identity). The status page should show `ip 10.10.10.10 dhcp` (or a lease from your LAN) and `status READY`.
2. `[I]`, `[1]`, type `replace`, Enter. The disk is the 1024 MiB `QEMU HARDDISK`, with `removes 0 partitions`.
3. `[I]` again and check `system installed`. Then leave the page with Esc.
4. "Pull the stick": detach the image and boot from the SATA disk.

```sh
qm stop 100
qm set 100 --delete ide0 --boot order=sata0
qm start 100
```

`--delete ide0` keeps the image as `unused0` instead of destroying it. Re-attach it
with `qm set 100 --ide0 local-lvm:vm-100-disk-0 --boot order=ide0` when you want to
update the installed system. A worker booted from its disk carries no install
payload, and its log says so: `BOOTPAY: ABSENT`.

Without a console, `qm` can type and look for you. This is how the screenshots
on this page were taken:

```sh
qm sendkey 100 i                                    # one key; "ret" is Enter, "esc" is Esc
echo "screendump /tmp/bark.ppm" | qm monitor 100    # the screen, as an image
```

### 5. Read the full log from the serial port

`--serial0 socket` mirrors the kernel log to a UNIX socket on the host. Unlike
the screen, it keeps everything:

```sh
qm stop 100 && qm start 100
timeout 12 socat -u UNIX-CONNECT:/var/run/qemu-server/100.serial0 - > /root/bark/serial.log
grep -aE 'AHCI|BOOTDISK|IDENT|RTL8139|DHCP|ARP|LINK|LISTEN|BOOT-COMPLETE' /root/bark/serial.log
```

```text
PCI-AHCI: FOUND
AHCI-DISK: QEMU HARDDISK 2097152 sectors
BOOTDISK: 0/1 the only disk
IDENT-DISK: LOADED
PCI-RTL8139: FOUND
RTL8139-INIT: PASS
DHCP: PASS
RTL8139-IRQ: PASS
ARP-RESOLVE: PASS
LINK: PASS
HTTP-LISTEN: PASS
DISCOVERY-LISTEN: PASS
BOOT-COMPLETE
```

This is the [healthy boot](#a-healthy-boot) on the RTL8139 path: `LINK: PASS`
does appear here, and the `PCI-XHCI: NOT-FOUND` above it is expected. A few
other lines from the same log are worth knowing:

```text
[INFO][identstore] slot A seq 1: alias=bark user=maned (overrides the cmdline; boot with `nodisk` to ignore)
[INFO][simd] int32 kernel: avx2 (sse41=1 avx2=1 avx512=0 avx512bw=0 vnni=0, request=auto)
[INFO][smp] 4 of 4 core(s) online in 77 ms (init+settle 10, sipi+claim 1, park-wait 0, reporting 64)
[INFO][dhcp] lease 10.10.10.10 mask 255.255.255.0 gw 10.10.10.1 in 70 ms
[INFO][kheap] 332 MiB heap, payload cap 16 MiB (x86_106)
```

They show where the identity came from, which matrix kernel was picked, how
many cores came up, the lease, and the largest request the worker will accept.

### 6. First job

From the coordinator, with the address the worker is reachable at (here the
Proxmox host's, through the forward):

```sh
curl -s http://192.0.2.10:4780/api/status
```

```json
{"proto":1,"alias":"bark","kind":"x86","uptime_s":12,"requests":0,"jobs_running":0,"jobs_capacity":4,
 "ops":["matmul","add","sub", ... ,"packed_matmul"],"max_payload":16777216,"ir":3,"rf_slots":4096,
 "brand":"Intel Core 7 240H"}
```

Then the program from [Connect it to Maned](#connect-it-to-maned) below, with
`host = "192.0.2.10"`:

![A terminal running BARK_PASS=... maned-run hello.mnd --verify; flow mm outputs r as a 2x2 tensor 19, 22, 43, 50, then verify PASS, compared local interpreter vs routed targets](assets/img/screens/bark/first-job.png "The first job on the virtual worker: the matrix product, checked against the local interpreter.")

## Connect it to Maned

Bark answers a UDP broadcast probe on port 4781, so a worker on your LAN
announces itself without configuration:

```text
$ maned-run devices
ALIAS    KIND  ADDRESS            BUSY  OPS
rex      x86   10.0.0.21:4780     no    matmul,add,sub,mul,div,relu,transpose,...
bob      x86   10.0.0.22:4780     no    matmul,add,sub,mul,div,relu,transpose,...
```

If broadcast does not cross your network, probe directly:

```sh
maned-run devices --probe 10.0.0.21 --timeout 1000
```

The probe is the same UDP discovery request sent to one address, so the
optional `:PORT` is the discovery port, 4781 by default, not the HTTP port
4780. A worker behind a forward that only carries TCP 4780 cannot be probed;
name it in a `device::` block instead, which needs only 4780.

Then name it in a script and send it work:

```mnd
mnd::quantmax=1000;
mnd::quantmin=-1000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];

device::rex {
    host = "10.0.0.21";
    port = 4780;
    user = "maned";
    pass = env("BARK_PASS");
}

calc::lambda_flow mm(a, b) @device(rex) {
    a b matmul r =
} return r;
```

```text
$ BARK_PASS=... maned-run hello.mnd --verify
flow 'mm' outputs:
r : [2x2] = [19, 22, 43, 50]
verify: PASS (compared local interpreter vs routed targets)
```

`--verify` re-runs the same plan on the local interpreter and compares every
decoded remote output exactly. Use it on a machine's first job: it is the
difference between "the worker answered" and "the worker answered correctly".

`env("NAME")` is resolved at run time and never appears in a diagnostic. A
literal `pass = "..."` works and the linter warns about it every time.

### What the coordinator checks before sending work

Every worker answers `GET /api/status`, and `maned-run` reads it before
dispatching:

```json
{"proto":1,"alias":"bob","kind":"x86","uptime_s":170053,"requests":180,
 "jobs_running":0,"jobs_capacity":4,
 "ops":["matmul","add","sub","mul","div","relu","transpose", ...],
 "max_payload":33554432,"ir":2,"rf_slots":4096}
```

- **`ops`** is the capability check. A flow using an operation this worker does not advertise is refused in the pre-flight, not half way through.
- **`ir` and `rf_slots`** are the instruction-set ABI and the register budget. `rf_slots: 4096` is an ABI v2 worker; an older one reports 256, and `calc::ml::` takes `budget: 256` to size its round chunks for it.
- **`max_payload`** caps one request. `jobs_capacity` is how many jobs can queue.

From here, [Remote workers](guides/remote-workers.html) covers routing in
general, and [Training across Bark devices](guides/ml-parallel.html) covers
spreading model training over several of them.

## When something is wrong

The string on the screen *is* the diagnosis. The ones you can act on:

| String | Means | Do |
|---|---|---|
| `AHCI: NOT-FOUND` | Firmware is in RAID/RST mode — **or** this machine simply has no AHCI controller, which is normal for NVMe-only | Check the SATA mode first. If it is already AHCI, look for `NVME-DISK:` in the same log |
| `AHCI: NO-DISK` | The controller was found; no port survived bring-up | Photograph the log — the reason line below it is the real finding |
| `BOOTDISK: NONE (cannot tell which disk is ours - refusing to guess)` | More than one disk carries Bark | Remove the extra Bark disk. Bark binds to nothing rather than guess |
| `system installed · NOT bootable: re-run the install` | The install died before writing LBA 0 | Re-run the install. That is the repair |
| `this stick carries no system to install` | The image has no install payload | Nothing to do at the machine — you need a different image |
| `USB-ENUM: no CDC-ECM adapter found` | Dongle absent, on a port that did not enumerate, or in the wrong configuration | Reseat it and try other ports |
| `DHCP: FALLBACK` | No lease | Check the cable and the switch port |
| `[P]` shows `locked` | Three wrong passwords | Wait 60 seconds |

If the machine will not boot from its disk at all, insert the stick. That is
what "USB first in the boot order" is for.

## Known limits, stated plainly

- **No wireless.** USB CDC-ECM or (QEMU) PCI RTL8139 only.
- **No USB keyboard.** Firmware-presented PS/2 keyboards only, and there is no workaround at the machine.
- **No remote install.** Provisioning is done at the machine's own screen.
- **The password is plaintext on the stick**, unless the image was built in setup mode.
- **No shrinking, moving or resizing** an existing partition, ever.
- **4096-byte-sector NVMe cannot be an install target.** The machine still boots and still works.
- **A machine with both AHCI and NVMe disks**: the first controller found wins.
- **UEFI boot is bench-verified, not yet hardware-verified.** Treat a first CSM-less machine as a bring-up rather than a deployment; if the machine offers CSM, that is the path with hardware miles on it.

## Next

- [Remote workers](guides/remote-workers.html) — routing flows, async slots, dependency chains, and the Bark VM for when you have no hardware yet.
- [Training across Bark devices](guides/ml-parallel.html) — spreading `calc::ml::` training over a fleet.
- [How Maned runs your program](under-the-hood.html) — what happens between `maned-run` and a result.
