# System One (Kotlin) with the worker on Proxmox

This folder documents how we ran Fabiano Dicheti's **System One** in its
**Kotlin edition** ([`tutorials/system-one-kotlin`](../../../system-one-kotlin)),
with the XLM-RoBERTa worker running as a **virtual machine on Proxmox VE**
instead of a spare computer booted from a USB stick.

System One answers typed questions about short texts ("is this message
urgent, can it wait, or does it need care?"). A local **memory** of counts
answers in milliseconds when it has seen a text before. When it has not, it
asks a **teacher**, XLM-RoBERTa large running on a worker on the LAN, and
records the answer when the teacher is confident, so the same text is answered
from memory next time. Every computation is a `.mnd` program in the Maned
language, in integers; the Kotlin app handles files, processes, HTTP and JSON.

```
Mac                                                   Proxmox host
┌───────────────────────────────────────┐            ┌──────────────────────────────┐
│ Kotlin app (Decide.kt, Serve.kt)      │            │ VM 4780 "maned-xlm"          │
│   01_lookup.mnd  in-process (memory)  │  HTTP      │   Bark kernel                │
│   02_xlm_classify.mnd  via maned-run ─┼──:4780────▶│   maned-xlm-bark service     │
│   03_record.mnd        via maned-run  │            │   XLM-R large, int32, 1.85GB │
│ browser UI  http://127.0.0.1:8808     │            └──────────────────────────────┘
└───────────────────────────────────────┘
```

The professor's tutorial assumes a physical worker. A VM works too, but only
with a few QEMU settings that are not obvious (machine type, disk cache, timer
policy, boot order). Those settings, and the problems that led to each one,
are the reason this guide exists.

## Contents

- **[TUTORIAL.md](TUTORIAL.md)**: the step-by-step guide. It covers the
  Kotlin environment on the Mac, installing Maned, the first answers without
  a worker, creating the worker VM with `qm` commands, provisioning the model,
  daily use, and a troubleshooting table.

## Tested with

| | version |
|---|---|
| Mac | macOS on Apple Silicon (arm64) |
| Maned | 0.4.3 (`maned-run`, Kotlin binding `dev.maned:maned:0.4.3`) |
| JDK | OpenJDK 22.0.1 (22 to 25; 26 does not build yet) |
| Gradle / Kotlin plugin | Gradle 9.9.3 / Kotlin 2.3.21 |
| Proxmox VE | 9.0.3 (QEMU 10.0.2), Intel Core i5-7400 (AVX2) |
| Worker image | `maned-xlm-usb.img`, Bark v0.1 (`ebe88bca4d1c`) |

## Credits

The Maned language, System One, the Bark kernel and the `maned-xlm` worker
image are by Fabiano Dicheti. This folder adds only the notes needed to run
them on Proxmox. Original material:

- Project: [`tutorials/system-one-kotlin`](../../../system-one-kotlin)
- Tutorial: <https://maned-lang.com/tutorial.html>
- Worker machines: <https://maned-lang.com/bark-machines.html>
