# Kotlin/JVM — dev.maned:maned

*The step-by-step guide to running `.mnd` scripts from Kotlin (or any JVM
language), in-process. The artifact is
[`dev.maned:maned` on Maven Central](https://central.sonatype.com/artifact/dev.maned/maned);
the wrapper source lives at
[github.com/FabianoDicheti/maned-kotlin](https://github.com/FabianoDicheti/maned-kotlin).
For the contract all three bindings share, start at the
[Integration overview](bindings.html).*

## 1. Requirements, stated up front

- **JDK 22 or newer.** The binding uses the Foreign Function & Memory API,
  final in 22. There is no fallback path for older JDKs.
- **One JVM flag.** Every FFM consumer needs it; without it, JDK 22/23
  warn, JDK 24 warns loudly, and a future JDK refuses:

```text
--enable-native-access=ALL-UNNAMED
```

The binding detects the flag's absence and logs one actionable line rather
than letting the JVM's own warning be your first clue.

- **Gradle on your `PATH`.** The commands below call `gradle` directly;
  the project has no wrapper.

This page was run end to end with Temurin JDK 26.0.2.1, Gradle 9.7.1 and
`dev.maned:maned` 0.4.3 on macOS, resolving everything from Maven Central
into an empty Gradle cache.

Only section 7 (routing to a Bark worker) needs anything else: the
[maned toolchain](install.html), which puts `bark-vm` on your `PATH`.

## 2. A project, from zero

The dependency comes in two parts: the library, and a **platform
classifier jar** that carries the native engine library — `macos-universal`,
`linux-x86_64` or `linux-aarch64`. Nothing else to install.

```sh
mkdir -p scoring/src/main/kotlin && cd scoring
```

Every file on this page goes in this project, and every `gradle` command
runs from its top directory. When you are done it holds:

```text
scoring/
├── build.gradle.kts
├── scoring.mnd   pipeline.mnd   decimal.mnd   routed.mnd   data.csv
└── src/main/kotlin/
    ├── Scoring.kt    section 3
    ├── Errors.kt     section 4
    ├── Files.kt      section 5
    ├── Decimals.kt   section 6
    └── Routed.kt     section 7
```

The complete `build.gradle.kts`, for every section of this page. It picks
the classifier for the machine it runs on, adds `kotlinx-coroutines` for
section 6, and gives each later program its own task. Every task runs with
the FFM flag and with the project directory as its working directory, so
the scripts' relative `csv(...)` paths resolve:

```kotlin
plugins {
    kotlin("jvm") version "2.3.21"
    application
}
repositories { mavenCentral() }

// The classifier jar that carries the native engine for this machine.
val os = System.getProperty("os.name").lowercase()
val arch = System.getProperty("os.arch").lowercase()
val platform = when {
    os.contains("mac") -> "macos-universal"
    arch == "aarch64" || arch == "arm64" -> "linux-aarch64"
    else -> "linux-x86_64"
}

dependencies {
    implementation("dev.maned:maned:0.4.3")
    runtimeOnly("dev.maned:maned:0.4.3:$platform")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.10.2")  // section 6
}
application {
    mainClass.set("ScoringKt")
    applicationDefaultJvmArgs = listOf("--enable-native-access=ALL-UNNAMED")
}
tasks.named<JavaExec>("run") { workingDir = projectDir }

// One task per later example: gradle runErrors, runFiles, runDecimals, runRouted.
listOf("Errors", "Files", "Decimals", "Routed").forEach { name ->
    tasks.register<JavaExec>("run$name") {
        group = "application"
        classpath = sourceSets["main"].runtimeClasspath
        mainClass.set("${name}Kt")
        workingDir = projectDir
        jvmArgs("--enable-native-access=ALL-UNNAMED")
    }
}
```

Gradle 9.7.1 builds this without a `settings.gradle.kts`; add one
containing `rootProject.name = "scoring"` if your Gradle or IDE asks for
it.

Save the script every page in this section shares as `scoring.mnd`, in the
project directory:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::w = [[1,2],[0,1]];

calc::lambda_flow scoring(x, w) {
    w x matmul y =
} return y;

out::y = csv("y.csv");
```

## 3. First run

`src/main/kotlin/Scoring.kt`:

```kotlin
import dev.maned.Maned

fun main() {
    Maned.load("scoring.mnd").use { s ->
        val result = s.run("""{"x": [[2,0],[0,2]]}""")
        println("y = " + result.outputs["y"] + " | engine " + Maned.version())
    }
}
```

```text
$ gradle -q run
y = [[2,4],[0,2]] | engine 0.4.2
```

`engine` is the version of the native library inside the classifier jar:
the 0.4.3 artifact carries engine 0.4.2. Without `-q`, Gradle also prints
its task lines and `BUILD SUCCESSFUL`:

![A terminal: java -version printing OpenJDK 26.0.2.1 Temurin, then gradle run showing the tasks checkKotlinGradlePluginConfigurationErrors, processResources, compileKotlin, compileJava, classes and run, the line y = 2,4,0,2 | engine 0.4.2, and BUILD SUCCESSFUL](assets/img/screens/integration-kotlin/first-run.png "A real first run of section 3 on JDK 26 and Gradle 9.7.1.")

`Maned.load` parses and validates the script once and hands back an
`AutoCloseable` script handle — hence the `use` block. `run` takes the
payload as a JSON string and returns the same document `maned-serve`'s
HTTP API would, byte for byte.

## 4. Payloads and errors

The payload is JSON: one key per `in::` you want to override, tensors as
nested arrays of integers. Inputs you omit keep their script defaults —
`w` above. A key that names no input is refused with the message the HTTP
API answers 400, as a typed `ManedInputException` — never silently
ignored. `src/main/kotlin/Errors.kt`:

```kotlin
import dev.maned.Maned
import dev.maned.ManedInputException

fun main() {
    Maned.load("scoring.mnd").use { s ->
        try {
            s.run("""{"x": [[2,0],[0,2]], "nope": 7}""")
        } catch (e: ManedInputException) {
            println("${e::class.simpleName} status ${e.status}: ${e.body}")
        }
    }
}
```

```text
$ gradle -q runErrors
ManedInputException status 400: 'nope' names no request input
```

Every failure is a typed exception implementing the `ManedException`
interface, carrying `status`, `body` (the engine's own message) and
`script`. Each also extends the JVM exception you would expect:
`ManedInputException` is an `IllegalArgumentException`,
`ManedRuntimeException` an `IllegalStateException`, and
`ManedLoadException` a `RuntimeException`.

## 5. File routes: bytes in, file bytes back

A file-sourced input — `in::data = csv("data.csv")` — can be overridden by
name with raw bytes, and every `out::` comes back as the bytes of its
output file. Save as `pipeline.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=2;

in::data  = csv("data.csv");
in::scale = 100;

calc::lambda_flow gram(data, scale) {
    data transpose dT =
    dT data matmul raw =
    raw scale div g =
} return g;

out::g = csv("gram.csv");
```

The script reads `data.csv` when it loads, so the file has to exist even
though the program below sends its own bytes. Save as `data.csv`:

```text
1.5,2.0
0.5,1.0
2.5,0.0
```

`src/main/kotlin/Files.kt`:

```kotlin
import dev.maned.Maned

fun main() {
    Maned.load("pipeline.mnd").use { s ->
        val out = s.runFiles("data" to java.io.File("data.csv").readBytes())
        println("outputs: " + out.keys)
        print(out["g"]!!.decodeToString())
    }
}
```

```text
$ gradle -q runFiles
outputs: [g]
8.75,3.50
3.50,5.00
```

`g` is `dataᵀ·data` at two decimals: `1.5² + 0.5² + 2.5² = 8.75`.

One caution that saves an afternoon: a script's *own* `csv("data.csv")`
sources resolve against the **process working directory**, and on the JVM
setting `user.dir` does **not** chdir — Gradle daemons and app servers
start with a CWD nobody intended. Use absolute paths inside `.mnd` files,
or pin `workingDir` on the Gradle task, as the build file above does for
every task.

## 6. Exact decimals, with coroutines

![A maned wolf having coffee](assets/img/wolf-kotlin.png)

At `quantres > 0` the integers carry a decimal scale (`1999` means
`19.99`), and `result.decimals(name)` hands back exact `BigDecimal`s —
never floats. The binding also ships a `runAsync` suspend extension, so a
coroutine suspends on a dispatcher while the engine computes. Save as
`decimal.mnd`:

```mnd
mnd::quantmax=100000;
mnd::quantmin=-100000;
mnd::quantres=2;

in::prices = [1999, 2550, 999];
in::three  = 3;

calc::lambda_flow avg(prices, three) {
    prices tensor_sum total =
    total three div mean =
} return total, mean;

out::total = csv("total.csv");
out::mean  = csv("mean.csv");
```

`src/main/kotlin/Decimals.kt` (it needs the `kotlinx-coroutines-core`
dependency from section 2):

```kotlin
import dev.maned.Maned
import dev.maned.runAsync
import kotlinx.coroutines.async
import kotlinx.coroutines.runBlocking

fun main() = runBlocking {
    Maned.load("decimal.mnd").use { s ->
        val result = s.run("{}")
        println("total = " + result.decimals("total") + "  mean = " + result.decimals("mean"))

        val reference = result.outputs.toString()
        val agreed = (1..4).map {
            async { s.runAsync("{}").outputs.toString() == reference }
        }.all { it.await() }
        println("4 concurrent runs agree: $agreed")
    }
}
```

```text
$ gradle -q runDecimals
total = [55.48]  mean = [18.49]
4 concurrent runs agree: true
```

The four concurrent runs agreeing is not luck — it is the language's
determinism contract, and the binding's test suite asserts it byte for
byte.

## 7. Routing to a Bark worker

A script with a `device::` block dispatches its `@device` flows from
inside the JVM — to a [Bark machine](bark-machines.html) on your network,
or with `host = "local"` to the bundled local VM (the worker's real
compute core, spawned as a child process). The local case needs the
[maned toolchain](install.html) installed, which puts `bark-vm` on your
`PATH`. Save as `routed.mnd`:

```mnd
mnd::quantmax=30000;
mnd::quantmin=-30000;
mnd::quantres=0;

in::a = [[1,2],[3,4]];
in::b = [[5,6],[7,8]];

device::vm1 { host = "local"; }

calc::lambda_flow mm(a, b) @device(vm1) {
    a b matmul r =
} return r;

out::r = csv("r.csv");
```

`src/main/kotlin/Routed.kt`:

```kotlin
import dev.maned.Maned

fun main() {
    Maned.load("routed.mnd").use { s ->
        val result = s.run("{}")
        println("r = " + result.outputs["r"])
    }
}
```

```text
$ gradle -q runRouted
r = [[19,22],[43,50]]
```

Swap `host = "local"` for a worker's address and nothing else changes —
same code, same integers back.

![A terminal running the four later tasks: gradle -q runErrors prints ManedInputException status 400 and the refusal; runFiles prints outputs g and the rows 8.75,3.50 and 3.50,5.00; runDecimals prints total = 55.48 mean = 18.49 and 4 concurrent runs agree: true; runRouted prints r = 19,22,43,50](assets/img/screens/integration-kotlin/examples.png "Sections 4 to 7, each as its own Gradle task. The last one went through the local Bark VM.")

## 8. The API at a glance

| Call | What it does |
|---|---|
| `Maned.load(path)` | parse + validate once → an `AutoCloseable` script |
| `script.run(json)` | one JSON payload through → the `/run.json` result |
| `script.runFiles("name" to bytes)` | multipart twin: bytes in, `Map<String, ByteArray>` back |
| `script.runAsync(json)` | the suspend variant, for coroutines |
| `result.outputs` | decoded outputs, keyed by `out::` name |
| `result.tensor(name)` / `result.decimals(name)` | exact int64 data, or exact `BigDecimal`s |
| `Maned.io["scoring"]` | sugar: find `scoring.mnd` on the search path |
| `Maned.version()` | the bundled engine's version |

## 9. If something refuses to run

- **A warning about restricted methods, or a hard refusal** — the JVM flag
  from section 1 is missing. Put it in `applicationDefaultJvmArgs` (or
  `jvmArgs` on the task).
- **Native library extraction fails** — the classifier jar's library is
  extracted to `$XDG_CACHE_HOME/maned` → `~/.cache/maned` → the JVM temp
  dir, each candidate probed with a real `dlopen` (hardened containers
  often mount `/tmp` `noexec`). The refusal names every path tried;
  `-Dmaned.library.path=<file>` is the escape hatch.
- **A `ManedLoadException` saying `cannot open 'data.csv'`** — the
  JVM's working directory is not the project directory; see the caution in
  section 5.
- **`cannot spawn the Bark VM ('bark-vm')`** — the routed example needs
  the [toolchain install](install.html), which provides `bark-vm` on
  `PATH`.

Complete runnable projects for everything on this page — resolving the
published artifact from Maven Central — live in
[maned-kotlin/examples](https://github.com/FabianoDicheti/maned-kotlin/tree/master/examples):
`examples/scoring` (`gradle run`) and `examples/deepdive`
(`gradle runFiles`, `runDecimals`, `runRouted`).

## Next

- [Integration overview](bindings.html) — the contract shared with Python
  and Rust, and the platform matrix.
- [Language guide](guides/language.html) — the `.mnd` you are calling.
- [Remote workers](guides/remote-workers.html) — the routing these scripts
  inherit.
