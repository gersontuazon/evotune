# EvoTune benchmark results

All datasets are synthetic. Mock-provider scores measure deterministic, rule-based simulated behaviour. Local Ollama scores measure real model outputs on the listed synthetic examples. Prompt evolution optimises prompts and configurations independently of weight fine-tuning.

## Protocol

- Each benchmark uses distinct dev and holdout JSONL files. Deterministic scorers measure label accuracy, learning-outcome keyword coverage, schema-valid exact field matches, or required response keywords and tool evidence. The selected configuration is evaluated once on holdout after every method's dev work is complete.
- Every method uses the same hard model-call ceiling for a benchmark and seed. The ceiling covers the population × generation upper bound on complete dev evaluations plus one holdout evaluation, multiplied by the engine's upper bound on calls per record. The fixed baseline and compression each evaluate one configuration and leave unused budget. Random and GA use the same number of fresh challenger dev evaluations per seed. Actual calls can differ when candidates execute different numbers of nodes or agents.
- Compression applies EvoPrompt's filler compression, redundancy elimination, example reduction and semantic rewrite once each per LLM prompt, with fixed RNG seed 0. It preserves mandatory lines and leaves the engine structure in place. Random draws distinct valid configurations using 1–3 mutations of the baseline and ranks them only after sampling. GA uses the stock EvoTune selection, crossover, mutation, feasibility and stopping logic. Both searches rank with EvoTune fitness and the default 95% dev quality retention floor.
- By default, mock uses seeds 42, 43, 44 and Ollama uses seed 42. The mock GA uses the default population of 8 and 10-generation limit. Ollama uses population 4, 3 generations, temperature 0 and at most 64 generated tokens per call. The GA runs first in each seed to determine the random search count. Methods run serially against the same server, so model warm-up and server-side cache can affect wall time.

## Measurement

- Input/output tokens and calls in the table include all dev and holdout work. Search tokens/calls count challenger dev evaluations and exclude the baseline, fixed compression evaluation and holdout. Selected dev and holdout results are separate in the JSON files.
- Mock tokens are whitespace estimates and mock USD costs use simulated list prices. Ollama tokens are server-reported where available. Local Ollama incurs no API charge and its adapter reports cost as unavailable. Energy and hardware cost are unmeasured.
- Wall time uses a monotonic timer, CPU time is client process CPU time, and tracemalloc tracks Python allocation peaks per method. JSON also contains the cumulative client process peak RSS from getrusage. CPU time and memory exclude the separate Ollama process. The local provider returns actual inference responses, whereas mock returns rule-driven outputs without inference delays.
- Cells show mean [min–max] across seeds when values vary. Identical values are shown once. The JSON contains means, minima and maxima for all metrics, plus per-run hardware, configuration, model identity and resource usage.

## Results

| Provider | Benchmark | Method | Dev Q | Holdout Q | Holdout tok/record | Input tok | Output tok | Calls / cap | Cost USD | Search tok | Search calls | CPU s | Wall s |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mock | [agent_efficiency](results/mock/agent_efficiency.json) | baseline | 1.000 | 1.000 | 225.7 | 4,703.0 | 21.0 | 21.0 / 969 | 0.00047 (estimated) | 0.0 | 0.0 | 0.024 [0.019–0.028] | 0.024 [0.019–0.028] |
| mock | [agent_efficiency](results/mock/agent_efficiency.json) | compression | 1.000 | 1.000 | 192.7 | 4,010.0 | 21.0 | 21.0 / 969 | 0.00041 (estimated) | 0.0 | 0.0 | 0.021 [0.017–0.027] | 0.021 [0.017–0.027] |
| mock | [agent_efficiency](results/mock/agent_efficiency.json) | random | 1.000 | 1.000 | 199.3 [196.7–203.7] | 157,509.0 [147,178.0–163,222.0] | 729.0 [681.0–753.0] | 729.0 [681.0–753.0] / 969 | 0.01590 [0.01485–0.01647] (estimated) | 153,751.0 [143,387.0–159,449.0] | 708.0 [660.0–732.0] | 0.872 [0.641–1.040] | 0.873 [0.642–1.040] |
| mock | [agent_efficiency](results/mock/agent_efficiency.json) | evolution | 1.000 | 1.000 | 167.7 [161.7–170.7] | 142,488.0 [130,087.0–149,065.0] | 729.0 [681.0–753.0] | 729.0 [681.0–753.0] / 969 | 0.01439 [0.01314–0.01506] (estimated) | 139,015.0 [126,539.0–145,589.0] | 708.0 [660.0–732.0] | 0.675 [0.629–0.734] | 0.676 [0.629–0.734] |
| mock | [customer_support](results/mock/customer_support.json) | baseline | 1.000 | 1.000 | 169.9 | 3,374.0 | 20.0 | 20.0 / 968 | 0.00034 (estimated) | 0.0 | 0.0 | 0.019 [0.015–0.021] | 0.019 [0.015–0.021] |
| mock | [customer_support](results/mock/customer_support.json) | compression | 1.000 | 1.000 | 136.9 | 2,714.0 | 20.0 | 20.0 / 968 | 0.00028 (estimated) | 0.0 | 0.0 | 0.020 [0.013–0.026] | 0.020 [0.013–0.026] |
| mock | [customer_support](results/mock/customer_support.json) | random | 1.000 | 1.000 | 124.5 [115.9–129.9] | 111,971.3 [108,072.0–115,113.0] | 740.0 [716.0–752.0] | 740.0 [716.0–752.0] / 968 | 0.01135 [0.01095–0.01166] (estimated) | 109,680.0 [105,826.0–112,807.0] | 720.0 [696.0–732.0] | 0.717 [0.529–0.813] | 0.717 [0.529–0.813] |
| mock | [customer_support](results/mock/customer_support.json) | evolution | 1.000 | 1.000 | 64.9 | 78,802.0 [73,776.0–82,941.0] | 740.0 [716.0–752.0] | 740.0 [716.0–752.0] / 968 | 0.00803 [0.00752–0.00844] (estimated) | 76,988.0 [71,938.0–81,139.0] | 720.0 [696.0–732.0] | 0.710 [0.650–0.748] | 0.710 [0.650–0.748] |
| mock | [educational_simulation](results/mock/educational_simulation.json) | baseline | 1.000 | 1.000 | 157.4 | 3,228.0 | 63.0 | 21.0 / 969 | 0.00034 (estimated) | 0.0 | 0.0 | 0.014 [0.011–0.018] | 0.014 [0.011–0.018] |
| mock | [educational_simulation](results/mock/educational_simulation.json) | compression | 1.000 | 1.000 | 124.4 | 2,535.0 | 63.0 | 21.0 / 969 | 0.00027 (estimated) | 0.0 | 0.0 | 0.014 [0.011–0.019] | 0.014 [0.011–0.019] |
| mock | [educational_simulation](results/mock/educational_simulation.json) | random | 1.000 | 1.000 | 112.1 [103.4–117.4] | 102,689.3 [101,526.0–104,228.0] | 2,176.3 [2,159.0–2,203.0] | 749.0 [741.0–753.0] / 969 | 0.01070 [0.01058–0.01086] (estimated) | 101,982.7 [100,880.0–103,518.0] | 728.0 [720.0–732.0] | 0.523 [0.475–0.614] | 0.523 [0.475–0.614] |
| mock | [educational_simulation](results/mock/educational_simulation.json) | evolution | 1.000 | 1.000 | 51.1 [48.4–52.4] | 68,316.3 [63,531.0–72,545.0] | 2,171.0 [2,135.0–2,215.0] | 749.0 [741.0–753.0] / 969 | 0.00727 [0.00678–0.00769] (estimated) | 68,153.3 [63,356.0–72,362.0] | 728.0 [720.0–732.0] | 0.457 [0.401–0.523] | 0.457 [0.401–0.523] |
| mock | [prompt_compression](results/mock/prompt_compression.json) | baseline | 1.000 | 1.000 | 166.1 | 3,455.0 | 21.0 | 21.0 / 969 | 0.00035 (estimated) | 0.0 | 0.0 | 0.013 [0.012–0.013] | 0.018 [0.012–0.029] |
| mock | [prompt_compression](results/mock/prompt_compression.json) | compression | 1.000 | 1.000 | 135.1 | 2,804.0 | 21.0 | 21.0 / 969 | 0.00028 (estimated) | 0.0 | 0.0 | 0.012 [0.012–0.012] | 0.016 [0.012–0.024] |
| mock | [prompt_compression](results/mock/prompt_compression.json) | random | 1.000 | 1.000 | 115.1 [112.1–117.1] | 105,534.7 [99,468.0–109,050.0] | 725.0 [681.0–753.0] | 725.0 [681.0–753.0] / 969 | 0.01070 [0.01008–0.01106] (estimated) | 103,242.7 [97,123.0–106,813.0] | 704.0 [660.0–732.0] | 0.464 [0.418–0.495] | 0.712 [0.524–0.990] |
| mock | [prompt_compression](results/mock/prompt_compression.json) | evolution | 1.000 | 1.000 | 64.1 [61.1–70.1] | 71,723.7 [61,125.0–82,116.0] | 725.0 [681.0–753.0] | 725.0 [681.0–753.0] / 969 | 0.00732 [0.00625–0.00836] (estimated) | 69,890.7 [59,275.0–80,257.0] | 704.0 [660.0–732.0] | 0.413 [0.375–0.437] | 0.647 [0.527–0.881] |
| mock | [structured_extraction](results/mock/structured_extraction.json) | baseline | 0.000 | 0.000 | 192.1 | 3,273.0 | 560.0 | 20.0 / 968 | 0.00044 (estimated) | 0.0 | 0.0 | 0.021 [0.014–0.027] | 0.021 [0.014–0.027] |
| mock | [structured_extraction](results/mock/structured_extraction.json) | compression | 0.000 | 0.000 | 159.1 | 2,613.0 | 560.0 | 20.0 / 968 | 0.00037 (estimated) | 0.0 | 0.0 | 0.023 [0.014–0.034] | 0.023 [0.014–0.034] |
| mock | [structured_extraction](results/mock/structured_extraction.json) | random | 0.000 | 0.000 | 192.1 | 43,965.0 [43,757.0–44,105.0] | 8,288.0 | 296.0 / 968 | 0.00605 [0.00603–0.00607] (estimated) | 48,420.0 [48,212.0–48,560.0] | 276.0 | 0.299 [0.210–0.349] | 0.299 [0.210–0.350] |
| mock | [structured_extraction](results/mock/structured_extraction.json) | evolution | 0.000 | 0.000 | 192.1 | 38,169.0 [37,901.0–38,333.0] | 8,288.0 | 296.0 / 968 | 0.00547 [0.00545–0.00549] (estimated) | 42,624.0 [42,356.0–42,788.0] | 276.0 | 0.284 [0.204–0.327] | 0.284 [0.204–0.327] |
| mock | [swarm_efficiency (EXPERIMENTAL)](results/mock/swarm_efficiency.json) | baseline | 1.000 | 1.000 | 930.3 | 19,335.0 | 126.0 | 126.0 / 33,915 | 0.00196 (estimated) | 0.0 | 0.0 | 0.054 [0.053–0.055] | 0.054 [0.053–0.055] |
| mock | [swarm_efficiency (EXPERIMENTAL)](results/mock/swarm_efficiency.json) | compression | 1.000 | 1.000 | 784.3 | 16,269.0 | 126.0 | 126.0 / 33,915 | 0.00165 (estimated) | 0.0 | 0.0 | 0.057 [0.051–0.062] | 0.057 [0.051–0.062] |
| mock | [swarm_efficiency (EXPERIMENTAL)](results/mock/swarm_efficiency.json) | random | 1.000 | 1.000 | 302.8 [298.4–306.4] | 593,211.0 [556,380.0–631,469.0] | 3,906.0 [3,666.0–4,146.0] | 3,906.0 [3,666.0–4,146.0] / 33,915 | 0.06010 [0.05637–0.06398] (estimated) | 583,304.0 [546,200.0–621,796.0] | 3,816.0 [3,576.0–4,056.0] | 1.795 [1.713–1.865] | 1.795 [1.713–1.865] |
| mock | [swarm_efficiency (EXPERIMENTAL)](results/mock/swarm_efficiency.json) | evolution | 1.000 | 1.000 | 269.4 [263.4–278.4] | 300,127.7 [273,581.0–340,954.0] | 2,062.0 [1,914.0–2,286.0] | 2,062.0 [1,914.0–2,286.0] / 33,915 | 0.03043 [0.02774–0.03455] (estimated) | 288,676.7 [262,036.0–329,646.0] | 1,972.0 [1,824.0–2,196.0] | 1.086 [0.966–1.149] | 1.086 [0.967–1.149] |
| mock | [workflow_efficiency](results/mock/workflow_efficiency.json) | baseline | 1.000 | 1.000 | 457.3 | 9,522.0 | 63.0 | 63.0 / 2,907 | 0.00096 (estimated) | 0.0 | 0.0 | 0.031 [0.031–0.031] | 0.031 [0.031–0.031] |
| mock | [workflow_efficiency](results/mock/workflow_efficiency.json) | compression | 1.000 | 1.000 | 384.3 | 7,989.0 | 63.0 | 63.0 / 2,907 | 0.00081 (estimated) | 0.0 | 0.0 | 0.031 [0.031–0.032] | 0.031 [0.031–0.032] |
| mock | [workflow_efficiency](results/mock/workflow_efficiency.json) | random | 1.000 | 1.000 | 151.1 | 130,250.3 [89,810.0–156,825.0] | 865.0 [597.0–1,041.0] | 865.0 [597.0–1,041.0] / 2,907 | 0.01320 [0.00910–0.01589] (estimated) | 124,286.3 [83,578.0–151,037.0] | 820.0 [552.0–996.0] | 0.462 [0.322–0.549] | 0.462 [0.322–0.549] |
| mock | [workflow_efficiency](results/mock/workflow_efficiency.json) | evolution | 1.000 | 1.000 | 151.1 | 88,963.7 [53,550.0–112,953.0] | 593.0 [357.0–753.0] | 593.0 [357.0–753.0] / 2,907 | 0.00901 [0.00543–0.01145] (estimated) | 82,727.7 [47,078.0–106,877.0] | 548.0 [312.0–708.0] | 0.357 [0.234–0.435] | 0.357 [0.234–0.435] |
| ollama | [customer_support](results/ollama/customer_support.json) | baseline | 0.583 | 0.625 | 237.9 | 4,714.0 | 40.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.161 | 1.671 |
| ollama | [customer_support](results/ollama/customer_support.json) | compression | 0.500 | 0.500 | 202.9 | 4,014.0 | 40.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.211 | 3.717 |
| ollama | [customer_support](results/ollama/customer_support.json) | random | 0.583 | 0.375 | 190.9 | 22,051.0 | 208.0 | 104.0 / 152 | unavailable | 17,881.0 | 84.0 | 0.975 | 21.762 |
| ollama | [customer_support](results/ollama/customer_support.json) | evolution | 0.750 | 0.375 | 168.9 | 20,063.0 | 208.0 | 104.0 / 152 | unavailable | 16,069.0 | 84.0 | 0.966 | 38.377 |
| ollama | [prompt_compression](results/ollama/prompt_compression.json) | baseline | 0.667 | 0.778 | 235.3 | 4,885.0 | 42.0 | 21.0 / 153 | unavailable | 0.0 | 0.0 | 0.182 | 2.855 |
| ollama | [prompt_compression](results/ollama/prompt_compression.json) | compression | 0.667 | 0.778 | 202.3 | 4,192.0 | 42.0 | 21.0 / 153 | unavailable | 0.0 | 0.0 | 0.223 | 2.932 |
| ollama | [prompt_compression](results/ollama/prompt_compression.json) | random | 0.833 | 0.778 | 179.3 | 21,464.0 | 210.0 | 105.0 / 153 | unavailable | 17,251.0 | 84.0 | 1.037 | 13.823 |
| ollama | [prompt_compression](results/ollama/prompt_compression.json) | evolution | 0.667 | 0.667 | 168.3 | 18,725.0 | 210.0 | 105.0 / 153 | unavailable | 14,611.0 | 84.0 | 0.981 | 15.078 |
| ollama | [structured_extraction](results/ollama/structured_extraction.json) | baseline | 0.750 | 0.500 | 242.1 | 4,418.0 | 416.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.174 | 11.097 |
| ollama | [structured_extraction](results/ollama/structured_extraction.json) | compression | 0.667 | 0.375 | 208.0 | 3,718.0 | 423.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.225 | 26.886 |
| ollama | [structured_extraction](results/ollama/structured_extraction.json) | random | 0.667 | 0.500 | 242.1 | 31,372.0 | 3,046.0 | 152.0 / 152 | unavailable | 29,588.0 | 132.0 | 1.523 | 121.332 |
| ollama | [structured_extraction](results/ollama/structured_extraction.json) | evolution | 0.667 | 0.500 | 242.1 | 29,788.0 | 3,144.0 | 152.0 / 152 | unavailable | 28,095.0 | 132.0 | 1.433 | 114.434 |
| ollama-qwen2.5-1.5b | [customer_support](results/ollama-qwen2.5-1.5b/customer_support.json) | baseline | 0.833 | 0.750 | 237.9 | 4,714.0 | 40.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.170 | 4.728 |
| ollama-qwen2.5-1.5b | [customer_support](results/ollama-qwen2.5-1.5b/customer_support.json) | compression | 0.833 | 0.750 | 202.9 | 4,014.0 | 40.0 | 20.0 / 152 | unavailable | 0.0 | 0.0 | 0.219 | 4.710 |
| ollama-qwen2.5-1.5b | [customer_support](results/ollama-qwen2.5-1.5b/customer_support.json) | random | 0.917 | 0.750 | 198.9 | 22,115.0 | 208.0 | 104.0 / 152 | unavailable | 17,881.0 | 84.0 | 1.022 | 27.093 |
| ollama-qwen2.5-1.5b | [customer_support](results/ollama-qwen2.5-1.5b/customer_support.json) | evolution | 0.917 | 0.875 | 190.9 | 20,659.0 | 208.0 | 104.0 / 152 | unavailable | 16,489.0 | 84.0 | 0.970 | 31.473 |
| ollama-qwen2.5-1.5b | [prompt_compression](results/ollama-qwen2.5-1.5b/prompt_compression.json) | baseline | 1.000 | 1.000 | 235.3 | 4,885.0 | 42.0 | 21.0 / 153 | unavailable | 0.0 | 0.0 | 0.196 | 9.865 |
| ollama-qwen2.5-1.5b | [prompt_compression](results/ollama-qwen2.5-1.5b/prompt_compression.json) | compression | 1.000 | 1.000 | 202.3 | 4,192.0 | 42.0 | 21.0 / 153 | unavailable | 0.0 | 0.0 | 0.243 | 19.776 |
| ollama-qwen2.5-1.5b | [prompt_compression](results/ollama-qwen2.5-1.5b/prompt_compression.json) | random | 1.000 | 1.000 | 179.3 | 21,464.0 | 210.0 | 105.0 / 153 | unavailable | 17,251.0 | 84.0 | 1.118 | 87.357 |
| ollama-qwen2.5-1.5b | [prompt_compression](results/ollama-qwen2.5-1.5b/prompt_compression.json) | evolution | 1.000 | 1.000 | 120.3 | 17,237.0 | 210.0 | 105.0 / 153 | unavailable | 13,555.0 | 84.0 | 1.036 | 52.035 |

## Evolution on holdout

Positive percentages indicate fewer tokens per record for evolution. Quality differences are percentage points. Savings accompanied by quality losses are tradeoffs.

| Provider | Benchmark | vs baseline | vs compression | vs random |
|---|---|---|---|---|
| mock | agent_efficiency | +25.7% tokens saved, +0.0 pp quality | +13.0% tokens saved, +0.0 pp quality | +15.9% tokens saved, +0.0 pp quality |
| mock | customer_support | +61.8% tokens saved, +0.0 pp quality | +52.6% tokens saved, +0.0 pp quality | +47.9% tokens saved, +0.0 pp quality |
| mock | educational_simulation | +67.5% tokens saved, +0.0 pp quality | +58.9% tokens saved, +0.0 pp quality | +54.4% tokens saved, +0.0 pp quality |
| mock | prompt_compression | +61.4% tokens saved, +0.0 pp quality | +52.5% tokens saved, +0.0 pp quality | +44.3% tokens saved, +0.0 pp quality |
| mock | structured_extraction | +0.0% tokens saved, +0.0 pp quality | -20.7% tokens saved, +0.0 pp quality | +0.0% tokens saved, +0.0 pp quality |
| mock | swarm_efficiency | +71.0% tokens saved, +0.0 pp quality | +65.6% tokens saved, +0.0 pp quality | +11.0% tokens saved, +0.0 pp quality |
| mock | workflow_efficiency | +67.0% tokens saved, +0.0 pp quality | +60.7% tokens saved, +0.0 pp quality | +0.0% tokens saved, +0.0 pp quality |
| ollama | customer_support | +29.0% tokens saved, -25.0 pp quality | +16.8% tokens saved, -12.5 pp quality | +11.5% tokens saved, +0.0 pp quality |
| ollama | prompt_compression | +28.5% tokens saved, -11.1 pp quality | +16.8% tokens saved, -11.1 pp quality | +6.1% tokens saved, -11.1 pp quality |
| ollama | structured_extraction | +0.0% tokens saved, +0.0 pp quality | -16.4% tokens saved, +12.5 pp quality | +0.0% tokens saved, +0.0 pp quality |
| ollama-qwen2.5-1.5b | customer_support | +19.8% tokens saved, +12.5 pp quality | +5.9% tokens saved, +12.5 pp quality | +4.0% tokens saved, +12.5 pp quality |
| ollama-qwen2.5-1.5b | prompt_compression | +48.9% tokens saved, +0.0 pp quality | +40.5% tokens saved, +0.0 pp quality | +32.9% tokens saved, +0.0 pp quality |

### Qwen2.5 holdout comparison

Each cell reports quality retained and tokens per record saved relative to that model's baseline, with retention assessed against the 95% target. These small holdout sets contain 8–12 records, so one binary-scored record changes quality by about 8–12 percentage points (12.5 points at 8 records).

| Benchmark | Method | Qwen2.5 0.5B | Qwen2.5 1.5B |
|---|---|---|---|
| prompt_compression | compression | 100.0% (met), +14.0% | 100.0% (met), +14.0% |
| prompt_compression | random | 100.0% (met), +23.8% | 100.0% (met), +23.8% |
| prompt_compression | evolution | 85.7% (missed), +28.5% | 100.0% (met), +48.9% |
| customer_support | compression | 80.0% (missed), +14.7% | 100.0% (met), +14.7% |
| customer_support | random | 60.0% (missed), +19.8% | 100.0% (met), +16.4% |
| customer_support | evolution | 60.0% (missed), +29.0% | 116.7% (met), +19.8% |

## Engine efficiency on holdout

These are counts per holdout split. For the swarm, each executed step is an agent turn.

| Benchmark | Method | Model calls | Tool calls | Steps |
|---|---|---:|---:|---:|
| agent_efficiency | baseline | 9.0 | 5.0 | 14.0 |
| agent_efficiency | compression | 9.0 | 5.0 | 14.0 |
| agent_efficiency | random | 9.0 | 4.0 [2.0–5.0] | 13.0 [11.0–14.0] |
| agent_efficiency | evolution | 9.0 | 3.0 [2.0–5.0] | 12.0 [11.0–14.0] |
| swarm_efficiency | baseline | 54.0 | 0.0 | 54.0 |
| swarm_efficiency | compression | 54.0 | 0.0 | 54.0 |
| swarm_efficiency | random | 18.0 | 0.0 | 18.0 |
| swarm_efficiency | evolution | 18.0 | 0.0 | 18.0 |
| workflow_efficiency | baseline | 27.0 | 0.0 | 27.0 |
| workflow_efficiency | compression | 27.0 | 0.0 | 27.0 |
| workflow_efficiency | random | 9.0 | 0.0 | 9.0 |
| workflow_efficiency | evolution | 9.0 | 0.0 | 9.0 |

## Structured extraction validity on holdout

| Provider | Method | Schema-valid responses / records |
|---|---|---:|
| mock | baseline | 0.0 / 8 |
| mock | compression | 0.0 / 8 |
| mock | random | 0.0 / 8 |
| mock | evolution | 0.0 / 8 |
| ollama | baseline | 4.0 / 8 |
| ollama | compression | 3.0 / 8 |
| ollama | random | 4.0 / 8 |
| ollama | evolution | 4.0 / 8 |

## Run context

- mock ran 7 benchmarks in 29.88 s summed method wall time. Model `mock-small`, version `mock-small@mock-v1`. Intel(R) Xeon(R) Processor, 8 logical CPUs available, 15.6 GiB RAM, Python 3.13.5.
- ollama ran 3 benchmarks in 373.96 s summed method wall time. Model `qwen2.5:0.5b`, version `9806541f10f4e7af6b1d5f99fed5d4aaec4beb41907c6465d8a9144d6a0f9d19`, Ollama 0.40.22. Intel(R) Xeon(R) Processor, 8 logical CPUs available, 15.6 GiB RAM, Python 3.13.5.
- ollama-qwen2.5-1.5b ran 2 benchmarks in 237.04 s summed method wall time. Model `qwen2.5:1.5b`, version `2304751c9569070cb5bd3ef97e4f7dd5f769cee5ed635fbd6775ceb62de6b7e6`, Ollama 0.40.22. Intel(R) Xeon(R) Processor, 8 logical CPUs available, 15.6 GiB RAM, Python 3.13.5.

The stock mock emits a JSON object with a single answer field and cannot copy the arbitrary reference field required by the extraction schema. Its zero extraction scores reflect this provider limitation.

Ollama gave the same structured_extraction configuration dev scores of 0.750 in the standalone baseline and 0.667 during evolution, with temperature 0 and seed 42 for both evaluations.

Reproduce from the repository root with `scripts/run_benchmarks.sh` or `scripts/run_benchmarks.sh --ollama` to add local Ollama measurements. For individual Ollama runs, pass `--model`, `--seeds` and `--benchmark` to `.venv/bin/python -m benchmarks.run --provider ollama`.
