# ac-ws2627-p14a

# Project 14a: Mid/Side Stereo Coding - Fixed

**Course:** Audio Coding Seminar WS 2026/27, TU Ilmenau  
**Team:** Arni Saha, Mubeen Khan, Shovan Mazumder, Soumen Talukder

## 📖 Project Overview
This repository contains the implementation and evaluation for **Project 14a: Mid/Side Stereo Coding - Fixed**. 

The baseline audio coder (provided in the starter kit) encodes the Left (L) and Right (R) channels independently. The goal of this project is to implement and evaluate a fixed Mid/Side (M/S) stereo coding mode. 

In M/S mode, the encoder transforms the L/R signals into a Mid signal \(M = (L + R) / \sqrt{2}\) and a Side signal \(S = (L - R) / \sqrt{2}\). The decoder reverses this with \(L = (M + S) / \sqrt{2}\) and \(R = (M - S) / \sqrt{2}\). 

Our experiment evaluates two threshold strategies for M/S coding:
1. **Min Rule:** The psychoacoustic thresholds are computed on the original L and R signals, and the minimum threshold per band is shared by both M and S.
2. **Direct Rule:** The thresholds are computed directly on the M and S signals. 

## 📂 Repository Layout

```text
ac-ws2627-p14a/
│
├── starter_kit/                  # [PROVIDED] Starter kit (Do not touch)
├── Python-Audio-Coder/           # [PROVIDED] Baseline coder (Do not touch)
│
├── coder_ms/                     # [CREATED FOLDER] Our modified M/S coder copy
│   ├── audio_encoder.py          # [MODIFIED] Added mode flag & M/S logic
│   ├── audio_decoder.py          # [MODIFIED] Added mode flag & inverse M/S logic
│   └── PythonPsychoacoustics/
│       └── psyac_ms.py           # [CREATED] Core M/S quantization & threshold logic
│
├── results/                      # [CREATED FOLDER] Output CSVs and plots
├── verify_ms.py                  # [CREATED] Verification script
├── run_p14a.py                   # [CREATED] Main evaluation script
└── README.md                     # [MODIFIED] This file


---

## 🛠️ Setup Instructions

### Step 1: Install Python Packages

Ensure that Python 3.10 or later is installed.

Install the required dependencies:

```bash
python -m pip install numpy scipy matplotlib pandas soundfile dahuffman
```

### Step 2: Run the Verification Check

Before running any experiments, verify that the M/S transform and quantization logic are mathematically sound.

```bash
python verify_ms.py
```

The script should print three numbered checks and finish with:

```text
All checks passed.
```

**Note:** This step does not require the test audio clips.

### Step 3: Build the Shared Test Set

Download and prepare the official EBU SQAM test set (approximately 175 MB).

Run:

```bash
python -c "import sys; sys.path.insert(0, 'starter_kit'); import ac_kit as k; print(k.prepare_test_set())"
```

The command should finish with:

```text
sqam-v1
```

**Important:** If the script reports a warning about the `FALLBACK test set`, notify the team before proceeding.

---

## 🚀 Running the Experiments

### Step 4: Run the Evaluation Script

The evaluation script supports two experimental splits.

**Run the tuning split:**

```bash
python run_p14a.py --split tuning
```

**Run the final evaluation split:**

```bash
python run_p14a.py --split evaluation
```

### What Happens During Evaluation?

The script will:

1. Locate and load the stereo audio clips from the SQAM test set.
2. Calculate and display the Left/Right (L/R) channel correlations.
3. Run three coding configurations:
   - `lr` – Baseline Left/Right stereo coding.
   - `ms_min` – Mid/Side coding with shared masking thresholds.
   - `ms_direct` – Mid/Side coding with independent masking thresholds.
4. Evaluate each configuration at multiple quality settings:
   - 50
   - 100
   - 200
   - 400
5. Calculate bitrate and Signal-to-Noise Ratio (SNR) results.
6. Compare the coding methods at equivalent audio quality.

**Note:** The experiment may take several minutes to complete.

### Step 5: Check the Results

After the experiments finish, open the `results/` directory.

The script generates the following files:

| Output | Description |
|---|---|
| `.csv` | Raw bitrate and SNR measurements. |
| `_summary.csv` | Bitrate savings at equal SNR. |
| `.png` | Graph comparing the rate-quality curves of the coding methods. |

---

## 💻 Code Implementation Details

This project introduces Mid/Side (M/S) stereo coding into the existing audio coding framework.

The implementation consists of five main Python files.

### 1. `psyac_ms.py` – M/S Core Logic (Created)

This file contains the new Mid/Side encoding logic.

**Main function:**

```python
MDCT_quant_enc_ms(xL, xR, ...)
```

The function:

- Accepts time-domain Left (L) and Right (R) audio signals.
- Transforms the signals into the MDCT domain.
- Calculates the Mid (M) and Side (S) components.
- Applies masking thresholds and quantization according to the selected coding rule.

**Supported coding rules:**

#### Rule 1: `min` – Shared Masking Threshold

This is our primary proposal.

- Calculates the masking thresholds for the original Left and Right channels.
- Selects the minimum threshold in each frequency band.
- Uses this shared threshold to quantize both Mid and Side channels.
- Transmits the shared scalefactors only once.

The objective is to reduce the bitrate by sharing scalefactor information between the Mid and Side channels.

#### Rule 2: `direct` – Independent Masking Thresholds

This is our extension to the primary proposal.

- Converts the original Left and Right signals into Mid and Side signals.
- Calculates individual masking thresholds for the Mid and Side channels.
- Quantizes both channels independently.

This approach provides a comparison against the shared-threshold method and behaves similarly to the original L/R coding approach.

### 2. `audio_encoder.py` – Modified

The original audio encoder has been modified to support Mid/Side stereo coding.

Changes include:

- Accepts an additional fourth command-line argument specifying the coding mode.
- Supports three modes:
  - `lr`
  - `ms_min`
  - `ms_direct`
- Writes the selected coding mode into the binary file header so that the decoder can identify the encoding configuration.
- For `ms_min`, Huffman-encodes and transmits the shared scalefactors only once.

### 3. `audio_decoder.py` – Modified

The original audio decoder has been modified to support the new M/S coding modes.

Changes include:

- Reads the coding mode from the binary file header.
- Identifies whether the encoded audio uses L/R or M/S coding.
- Decodes the Mid and Side channels when an M/S mode is detected.
- Reconstructs the original Left and Right channels using the inverse Mid/Side transform.

The reconstruction equations are:

\[
L = \frac{M+S}{\sqrt{2}}
\]

\[
R = \frac{M-S}{\sqrt{2}}
\]

*Note: These equations assume an orthonormal M/S transform.*

### 4. `verify_ms.py` – Verification Script (Created)

This script performs three checks to verify the correctness of the M/S implementation.

**Check 1: Forward and Inverse Transform**

Verifies that applying the forward M/S transform followed by the inverse transform reconstructs the original L/R signals to floating-point precision.

**Check 2: Identical Channel Verification**

Verifies that when:

\[
L = R
\]

the Side channel becomes exactly zero:

\[
S = 0
\]

It also checks that the quantized Side channel contains only zero values.

**Check 3: Full Encode/Decode Verification**

Performs a complete encoding and decoding test at a very high quality setting (1000).

The test verifies that the M/S coding path works correctly and does not introduce unexpected differences compared to the baseline implementation.

### 5. `run_p14a.py` – Experiment and Evaluation Script (Created)

This script manages the complete experimental evaluation.

Its main responsibilities include:

- Loading only stereo audio clips from the SQAM test set.
- Calculating L/R channel correlations.
- Running the quality sweep for all three coding configurations:
  - Baseline (`lr`)
  - Shared-threshold M/S (`ms_min`)
  - Independent-threshold M/S (`ms_direct`)
- Evaluating multiple quality settings (50, 100, 200, 400).
- Collecting bitrate and SNR measurements.
- Generating CSV reports and rate-quality comparison graphs.

**Equal-Quality Interpolation**

Since the audio coder does not provide a fixed bitrate setting, direct bitrate comparisons at identical quality levels are not possible.

To address this, we use interpolation on the measured SNR curves.

This allows us to estimate the bitrate required by each coding method at the same measured SNR and calculate the corresponding bitrate savings of M/S coding compared to the baseline L/R approach.

---

## 🎯 Project Objective

The primary objective of this project is to investigate whether Mid/Side stereo coding can reduce the bitrate of stereo audio signals while maintaining comparable audio quality.

We compare three approaches:

| Coding Mode | Description |
|---|---|
| `lr` | Conventional Left/Right stereo coding (baseline). |
| `ms_min` | Mid/Side coding using a shared minimum masking threshold. |
| `ms_direct` | Mid/Side coding using independent masking thresholds. |

The main evaluation criterion is **bitrate savings at equal SNR**.

By comparing these approaches on the official EBU SQAM stereo test set, we aim to evaluate the effectiveness of shared masking thresholds in reducing the bitrate of stereo audio coding.

---

