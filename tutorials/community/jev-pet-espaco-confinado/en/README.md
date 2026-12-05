# Jev: confined space safety (PET NR-33) with the Maned language

**Author:** Herick Hoelscher ([@herickhoelscher](https://github.com/herickhoelscher)) and group (co-authors in the commit)
**Tested with:** Maned 0.4.3 on Windows with WSL2 (Ubuntu 22.04) and Bark workers in QEMU VMs
**Code:** [herickhoelscher/jev-pet-espaco-confinado](https://github.com/herickhoelscher/jev-pet-espaco-confinado)

Postgraduate project on the **Maned** language, applied to a workplace safety use case. For the step-by-step installation and usage guide, see [TUTORIAL.md](TUTORIAL.md). Português: [../pt-br/README.md](../pt-br/README.md).

## The problem

Teams that enter confined spaces need a **PET** (Permissão de Entrada e Trabalho, the entry and work permit required by the Brazilian NR-33 standard), and they must complete several steps before and during the activity. Some examples of confined spaces: underground vaults, cable galleries, transformer chambers and tanks.

The steps are:
- PPE, with a photo of it in the app;
- NR-33 training;
- gas measurement;
- attendant (vigia);
- energy lockout;
- rescue plan.

The project answers two questions:

1. **What is the risk of this report and which step failed?** Each written activity report receives:
   - a risk level: low, medium or high;
   - the PET step that failed, or "none".
2. **Which step prevents the most accidents?** To answer this, a program analyzes a history of activities.

## Project parts

| Part | What it is |
|---|---|
| **Maned** | A programming language built for distributed computing that uses only integers. All the project's computation lives in `.mnd` programs. |
| **Jev (System One)** | The report classifier. It was built by following Maned's System One tutorial and adapted to the PET. The interface runs at `http://localhost:8808`. |
| **Memory** | A count table that learns from each answer. When it recognizes a report, it answers on its own in milliseconds. |
| **XLM-R** | A language model running on the xlm VM. It turns the report into a vector of 1024 numbers and picks the closest answer. It is only called when the memory is not certain. |
| **Laboratory** | The PC (controller) and three Bark workers in virtual machines: worker1 (10.0.0.21), worker2 (10.0.0.22) and xlm (10.0.0.23). It includes the `.mnd` cases that show Maned distributing computation across machines. |

## How the Jev answers a report

1. **The report arrives as text.**
2. **Maned turns the text into numbers**, using the XLM-R tokenizer.
3. **The memory (`01_lookup.mnd`) looks for similar reports** it has already learned. If it knows the report and is certain enough, it answers right away.
4. **If it is not certain, the report goes to XLM-R (`02_xlm_classify.mnd`)** on the xlm VM. It compares the report's vector with each possible answer. Each answer is represented:
   - by a written description;
   - by a prototype, which is the average of its training reports.
5. **When XLM-R is confident, the memory learns the answer (`03_record.mnd`).** Next time, the memory answers on its own.
6. **Each answer comes with a color** that shows how certain the memory is:
   - green: answers on its own;
   - yellow: check it;
   - red: human review.

The step analysis (`07_analise_etapas.mnd`) runs separately. It compares the accident rate with and without each step.

## Data

All data is **fictitious**, written for this project. None of it comes from any company.

| Data | Amount |
|---|---|
| Training reports | 126 |
| Variations (the same cases in other words) | 42 |
| Unseen reports (never seen by the system) | 42 |
| Possible answers | 10 (3 risk levels + 7 steps) |
| Candidate descriptions tested | 100 |
| Activities in the analysis history | 2000 |

## Results

Accuracy on unseen reports, which is the honest number:

| Question | Accuracy |
|---|---|
| Risk level | 76.1% |
| Failed step | 88.0% |

When the memory already knows a report, the response time drops from about 550 ms to about 190 ms.

In the analysis of the 2000 activities:
- **gas measurement** is the step that prevents the most accidents: 31.2% accidents without it and 5.7% with it;
- the **rescue plan** is the step that best keeps an accident from being severe.

## Project repository structure (https://github.com/herickhoelscher/jev-pet-espaco-confinado)

| Folder or file | Contents |
|---|---|
| `jev-seguranca-trabalho/` | The Jev: `.mnd` programs, reports, interface and the `.bat` files to run it on Windows. |
| `laboratorio/` | The laboratory with the 3 VMs and the Maned cases. |
| `Como rodar o Jev PET em espaco confinado/` | The README and tutorial in Portuguese. |
| `How to run the Jev confined space PET/` | This README and the tutorial in English. |
| `ABRIR_JEV.url` | Shortcut that opens the Jev in the browser. |
| `ABRIR_NO_VSCODE.bat` | Opens the project in VS Code. |

## Credits

The Maned language, Bark, the XLM-R worker and the System One tutorial are by Fabiano Dicheti ([maned-lang.com](https://maned-lang.com)). This repository adds the laboratory, the adaptation to the confined space PET and the scripts to run everything on Windows.
