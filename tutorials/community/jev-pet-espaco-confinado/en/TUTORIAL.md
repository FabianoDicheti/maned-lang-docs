# How to run the confined space safety Jev (PET NR-33) with the Maned language

This tutorial shows how to install, start and use the project on Windows: the 3 virtual machines (worker1, worker2 and xlm), the Jev at `http://localhost:8808` and the Maned language cases.

All reports and activities in the project are fictitious. The Jev interface and the project files are in Portuguese; their names are kept as they appear on screen, with the English meaning next to them.

## 1. What you need

- Windows 10 or 11 with WSL2 and Ubuntu 22.04.
- Virtualization enabled in the BIOS (SVM Mode on AMD, VT-x on Intel).
- At least 16 GB of RAM (32 GB recommended). The xlm VM, which runs XLM-R, uses 8 GB.
- About 5 GB of free disk space.
- Internet access the first time (to download the packages and the 1.85 GB XLM-R model).
- VS Code (optional, to run the cases from the editor).

### Enable virtualization in the BIOS (only once)

Example on the ASUS TUF B450M board:

1. Restart the PC and press `Del` during boot.
2. Press `F7` (Advanced Mode).
3. Go to Advanced > CPU Configuration > SVM Mode = Enabled.
4. Press `F10` to save.

Without this, Ubuntu (WSL2) does not start and asks you to check that virtualization is enabled in the BIOS.

## 2. Install (first time only)

The project code lives at https://github.com/herickhoelscher/jev-pet-espaco-confinado. Get it with `git clone https://github.com/herickhoelscher/jev-pet-espaco-confinado` or with GitHub's **Code > Download ZIP** button and unzip it into a Windows folder. The steps below start from that folder.

1. In the `laboratorio` (laboratory) folder, double-click `INSTALAR_E_RODAR.bat` (install and run). It:
   - installs the laboratory in Ubuntu;
   - starts worker1 and worker2;
   - runs the 13 cases.

   At the end it should print `RESULTADO: todos os casos passaram` (all cases passed).
2. In the `jev-seguranca-trabalho` folder, double-click `JEV_INSTALAR_E_RODAR.bat`. It:
   - downloads the XLM-R model;
   - prepares the xlm VM;
   - trains and evaluates the memory;
   - opens the Jev in the browser.

Neither asks for a password. The administrator steps run on their own with `wsl -u root`.

## 3. Start the project (every day)

1. In the `jev-seguranca-trabalho` folder, double-click `JEV_ABRIR.bat` (open Jev).
2. Wait for these to open:
   - **3 VM windows**: worker1 (10.0.0.21), worker2 (10.0.0.22) and xlm (10.0.0.23). Each shows its name, IP, `READY` status and the last log lines;
   - **a terminal window** called "Jev - PET em espaco confinado";
   - **the browser** at `http://localhost:8808` (the Jev).
3. Keep the "Jev - PET em espaco confinado" window open. Closing it shuts the Jev down.

To open the Jev in the browser again, use the `ABRIR_JEV.url` shortcut in the project root.

## 4. Use the Jev (http://localhost:8808)

1. Under **Pergunta** (question), choose what you want to know:
   - **Nível de risco** (risk level): low, medium or high;
   - **Etapa que falhou** (failed step): PPE and photo, NR-33 training, gas measurement, attendant, energy lockout, rescue plan or none;
   - **As duas** (both): both questions together;
   - **Livre** (free): no fixed answers.
2. Write the activity report, or click one of the examples.
3. Choose the **Exigência para a memória responder sozinha** (how much certainty the memory needs to answer on its own): Baixa (low), Média (medium) or Alta (high).
4. To force XLM-R to always run and teach the memory, turn on **Modo treino** (training mode).
5. Click **Classificar** (classify).

The colors show how certain the memory is about the answer. They are not the risk level.

| Color | Meaning |
|---|---|
| Green | The memory answers on its own, in about 10 ms. |
| Yellow | The answer is given, but someone should check it. |
| Red | Low certainty. Needs human review. |

When the memory is not certain, the Jev asks XLM-R on the xlm VM (about 350 ms), and its answer teaches the memory.

The **Análise das etapas** (step analysis) tab shows which PET step prevents the most accidents, computed over 2000 fictitious activities. To see it in the terminal, use `JEV_ANALISE.bat`.

## 5. Run the Maned cases

The VMs must be running (step 3). Pick one of three ways.

### Option A: CASOS.bat (the simplest)

1. In the `laboratorio` folder, double-click `CASOS.bat` (cases).
2. It shows the code of each case. Press `Enter` to run it and `Enter` again to go to the next one.

By default it runs cases 04, 14, 07, 08 and 11.

### Option B: VS Code

1. In the project root, double-click `ABRIR_NO_VSCODE.bat` (open in VS Code).
2. Open a `.mnd` file from the `laboratorio/casos` folder. For example, `14_mesma_conta_nos_tres.mnd`.
3. Press `Ctrl+Shift+B`. The case runs in the terminal at the bottom of VS Code.

Another way: menu **Terminal > Run Task...** and pick a case from the list (Caso 04, 14, 07, 08, 10 or 11).

### Option C: Ubuntu terminal

1. In the `laboratorio` folder, double-click `TERMINAL.bat`.
2. Type, for example:

```
maned-run 14_mesma_conta_nos_tres.mnd --verify
```

To list the workers that answer on the network, type `maned-run devices`.

### The cases

| Case | What it shows |
|---|---|
| 01 | First program: postfix notation, no parentheses. |
| 02 | A neural layer using only integers. |
| 03 | The local worker (Bark VM) that ships with Maned. |
| 04 | A calculation goes to worker1 and comes back. |
| 05 | A whole sequence of calculations in a single job on worker1. |
| 06 | worker1 computes and the PC finishes the calculation. |
| 07 | worker1 and worker2 working at the same time. |
| 08 | worker1 computes, the PC relays and worker2 finishes. |
| 09 | Markov chain on worker2. |
| 10 | Regression training split between worker1 and worker2. |
| 11 | A queue of 4 heavy jobs on worker1. |
| 12 | The same program becomes an HTTP API. |
| 13 | The check from the professor's PCA tutorial. |
| 14 | The same calculation on worker1, worker2 and the PC, with identical results. |

### How to know it worked

- **In the terminal** you see the results and the line `verify: PASS`. It means the PC redid the same calculation on its own and got the same result, bit for bit.
- **In the VM windows** you see the request arriving:
  - `[auth] login ok`;
  - `request path=/api/execute`;
  - `[exec] sync job ok`.

  The result values do not appear in the VM logs, only in the terminal.
- The VMs never talk to each other directly. The PC carries the value from one to the other.

## 6. Use the professor's machine as the worker (optional)

This only works if the PC running the Jev is on the same network as the professor's machine. It does not work through Parsec or remote access with the PC on another network.

1. Test the connection in the Command Prompt:

   ```
   curl http://PROFESSOR_IP:4780/health
   ```

2. Close the "Jev - PET em espaco confinado" window.
3. In the `jev-seguranca-trabalho` folder, run:

   ```
   JEV_ABRIR.bat PROFESSOR_IP USER PASSWORD
   ```

4. To go back to the xlm worker on your PC, run `JEV_ABRIR.bat` with nothing after it.

## 7. Shut down

Close the Jev and VM windows. To shut everything down at once, run in the Command Prompt:

```
wsl --shutdown
```

## 8. Common problems

| Problem | What to do |
|---|---|
| Ubuntu does not start ("virtualization") | Enable SVM Mode or VT-x in the BIOS (step 1). |
| A case fails with a connection error | The VMs are off. Run `JEV_ABRIR.bat`. |
| `localhost:8808` does not open | The "Jev - PET em espaco confinado" window was closed. Run `JEV_ABRIR.bat` again. |
| The PC is slow | Close other programs. The project uses about 10 GB of RAM with the 3 VMs running. |
| The xlm VM does not start | It needs 8 GB. Raise the WSL memory in `%UserProfile%\.wslconfig` (`[wsl2]` and `memory=12GB`) and run `wsl --shutdown`. |

The worker passwords live only in Ubuntu, under `~/.config/maned/`, and never in the `.mnd` files.
