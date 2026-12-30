# AV CryptoLab · Phase 04

A local workbench for editing trusted Python algorithms and checking their functional behavior. The included Caesar cipher is insecure and intended for education. The custom template raises `NotImplementedError` until you implement it.

## Launch on Windows

Double-click **Start-CryptoLab.cmd** in this folder, or run `.\Start-CryptoLab.cmd` in PowerShell. Use the local URL printed in the console (normally http://127.0.0.1:8501). Press Ctrl+C in that console to stop the server. The launcher uses the existing .venv and loads the project's loopback-only configuration. The application works offline. On a fresh environment, install the dependencies once with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Custom algorithm design studio

Open **Design studio** in the sidebar. Custom algorithms are experimental and unsuitable for protecting sensitive information without independent security evaluation. The studio shares the existing SQLite algorithm IDs, revisions, notebooks and pipeline library. Opening the app adds tables for specifications, cases, measurements and revision links. Existing source revisions have blank project details until you supply them.

### Project and source

1. Select an existing project or expand **Create project** to start with the unimplemented template. The numeric project ID is unique within the local library and survives renaming.
2. In **Project details**, enter the specification, assumptions, supported inputs, key requirements, status, notes and limitations. Key requirements are descriptive. Keep actual keys out of the specification. **Save project** records changed details as a revision.
3. **Configurable parameters** accepts a JSON object of nonsecret settings. In studio experiments only, your Python code can read the selected revision's settings through the global `PARAMETERS`. Each worker gets its own copy. The existing two-argument interface is preserved.
4. In **Source**, choose the full module or the separate `encrypt` and `decrypt` views. The latter edit just the selected function and its decorators. Use the full module for imports, helpers or repeated definitions. Click **Apply** inside the offline Ace editor before validating or saving. A plain text editor is also available. Save before switching views. Validation and saving never execute the draft.
5. Use **History** to compare source and specification side by side. **Restore earlier revision** saves the selected content as the current revision, preserving later revisions. The project name, ID, test cases and notebook links stay with the project. The original Algorithm editor also shares the source history and inherits the most recent studio specification.
6. **Transformations** opens the shared Operation Composer. Add and reorder stages manually, inspect intermediate values and generate a reverse table when supported. Saved pipelines remain independent of Python source.

### Functional experiments

Choose one saved revision or a pair and select **Round trip**, **Encrypt** or **Decrypt**. Supply text or hex-encoded binary input and a test key. An optional expected output checks the first operation. Round trips also check that decryption exactly recovers the input. The boundary option adds empty input and a Unicode or binary fixture. In standalone decryption mode these fixtures are raw ciphertext inputs, so rejection can be expected.

**Save case** stores a new local case with the input, optional expected output, operation, revision selection and boundary settings in plain text. Name and save a case before running to link its measurements. **Load case** clears the key. Re-enter it and click **Run experiment** to replay. Randomized or environment-dependent implementations may produce different outputs on replay.

Each operation runs through the existing three-second subprocess timeout. A timeout stops the remaining checks. Expand the result rows to inspect expected and actual values, exceptions or explicitly returned intermediate dictionaries. **Completed** indicates successful execution without an expected value. Measurements include worker startup. **Save measurements** stores the case ID when available, timestamp, revisions, sample labels, outcomes, byte counts and durations. It omits keys, actual outputs, exception messages and intermediate values.

### Documentation and research packages

In **Notebook**, attach the latest results and save an entry. Select a saved entry and a specific project revision and press **Link entry**. Links point to the local notebook entry as it is edited.

In **Export**, press **Prepare ZIP** then download the package. It includes the current Python module, every revision's source and specification, project notes and known limitations, notebook link IDs, case definitions and saved measurements. Saved test inputs and expected values are omitted unless explicitly selected. Raw notebook documents remain in the notebook and can be exported there separately. Source history, project notes, case names and parameters are exported verbatim. Keep those fields free of embedded secrets.

## Functional validation

Choose **Functional validation** for the built-in reference ciphers. Vigenère and repeating-key XOR are insecure educational examples. Vigenère shifts ASCII letters only, preserves case and advances the letter key only on ASCII letters. Repeating-key XOR accepts any nonempty byte key. Caesar remains available in the Dashboard and editor.

AES-128-GCM, AES-256-GCM and ChaCha20-Poly1305 use the Python `cryptography` library. They require 16, 32 and 32 key bytes respectively. Enter raw keys as hex or click **Generate test key** for a random session key. The generated key is masked. Keep your own copy if you need it after navigating away. This offline workbench provides functional demonstrations, not production key management. Functional correctness cannot establish cryptographic security.

1. Select **Encrypt and verify**. Choose UTF-8, hex or Base64 plaintext, including empty data. Binary data can use hex or Base64. Choose Base64 or hex for the encoded packet.
2. For authenticated algorithms, optionally supply associated data. Each encryption obtains a fresh 12-byte nonce from the operating system. The encoded packet contains nonce, ciphertext and 16-byte tag in that order. Associated data is authenticated separately. Avoid nonce reuse with a given key.
3. Press **Run validation** to see both directions. Copy the full encoded packet for **Decrypt packet**. Select the matching packet encoding and supply the original key and associated data. Failed authentication yields no plaintext. Binary output falls back to hex if UTF-8 decoding fails.
4. Select **Compare a saved algorithm revision** to run that revision on the same input with its own key. The local two-argument API receives no associated data. Text mode requires UTF-8. Byte mode passes bytes to both parameters, reads the local key as hex and requires bytes back. A function can also return a pair like `(output, {"length": len(output)})` with a JSON-compatible dictionary. Only explicitly returned values appear. Avoid including secrets in that dictionary.

The table reports byte sizes before transport encoding. Reference timings measure in-process calls. Local timings include subprocess startup, so the two timings have different overhead. Encryption success records completion. Round trips require exact equality. A standalone decrypt checks completion and authentication where available.

**Run reference checks** uses bundled, public known answers, independent of the current form. Fixed nonce fixtures are isolated from interactive encryption. The modern checks also verify rejection of changed tags and associated data.

- AES-GCM uses example 1 for both key sizes in [NIST GCM examples](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Standards-and-Guidelines/documents/examples/AES_GCM.pdf).
- ChaCha20-Poly1305 uses [RFC 8439 section 2.8.2](https://www.rfc-editor.org/rfc/rfc8439#section-2.8.2).
- Repeating-key XOR uses the first 16 bytes from [Cryptopals challenge 5](https://cryptopals.com/sets/1/challenges/5). Vigenère uses the classroom example ATTACKATDAWN with LEMON.

## Research notebook

Run a check in **Functional validation** or **Testing laboratory**, then choose **Research notebook** and **Attach latest results**. This replaces the attached table with the most recent run, including the UTC timestamp and algorithm identity. A local comparison includes the saved algorithm ID and revision. Reference names identify the bundled implementations. The revision field is editable for manual notes.

Enter a title, hypothesis, formulas, observations, conclusions and Markdown notes. Save before switching pages. **Open experiment** restores a saved entry for editing. **New experiment** starts a separate record. JSON, CSV and Markdown downloads reflect the last save. CSV repeats the note fields for each measurement. Formulas and Markdown are stored as text.

Notebook entries share the local SQLite database. Attached results exclude keys, plaintext, packets, associated data, intermediate values and exception details. Manually entered notes and source code are stored verbatim. Keep secrets out of those fields. Repeating a run requires supplying your own inputs and keys again.

## Mathematical laboratory

Choose **Mathematical laboratory** in the sidebar. Pick an operation and edit its example inputs. Each lesson displays the formula, calculation trace, result, reversibility, limits, and a cryptographic use. The calculation and trace share the same integer operations. Only the clock drawing uses floating-point coordinates.

- Modular reduction, addition, subtraction, multiplication, inverse, and exponentiation accept moduli from 2 through 1,000,000. The clock shows the input residue and result. Large clocks label a sample of ticks. Inversion requires coprimality. Exponents range from 0 through 2⁶⁴−1, with exponent zero returning 1.
- GCD and extended Euclidean calculations accept signed decimal inputs of magnitude up to 2⁶⁴−1 and reject two zeros. The extended result includes both Bézout coefficients. Trial division limits prime checks, factorization, and Euler’s totient to one million. Values below 2 are nonprime. Factorization and totient require positive inputs.
- Base conversion accepts unsigned 64-bit values in binary, decimal or hexadecimal without prefixes. It emits uppercase digits without leading zeros. Other numeric operations read decimal text.
- XOR, AND, OR, NOT, shifts and rotations operate on unsigned 1–64 bit words. Operands must fit. Bit zero is the least significant bit on the right. Logical shifts discard bits and fill with zeros. Counts at least as large as the width clear the word. Circular rotations reduce the count modulo width. Counts are unsigned 64-bit integers.
- Substitution maps Unicode code points in parallel and leaves unlisted characters unchanged. To reverse it, the target must rearrange the source alphabet. Permutations accept 1–64 code points. For example, order `2,0,1` maps `ABC` to `CAB`. Choose inverse permutation with that same order to recover `ABC`.

## Operation composer

Enter a starting value, choose an operation and click **Add stage**. Adjust parameters in each card. Use the arrows to reorder or **Remove** to delete. The intermediate table quotes text to expose spaces and empty strings. Expand each calculation for details. Each stage consumes the previous output literally. For example, use an explicit base conversion when the next operation needs decimal digits.

The composer accepts up to 12 stages with 256 characters per field. A decimal integer can have at most 20 digits. The first invalid stage stops evaluation. **Generate reverse pipeline** requires each stage to preserve information on its declared domain. The app runs the inverse operations in reverse order and checks the recovered text before showing the result.

Reversal is conservative. Normalized spelling, discarded bits, collisions, and reduction of unrestricted integers block reversal even when one example happens to round-trip. Modular translations and invertible multiplications require canonical residues. For powers beyond exponent one, the composer requires a square-free modulus and an exponent coprime to its totient. A complete prime factor list reverses by multiplication. The reverse table includes the generated parameters.

**Save pipeline** stores the name, starting value, and stages in plain text in the local SQLite library. **Replace saved pipeline** updates the named entry. Select a saved name and click **Load pipeline** to restore it. Use distinct names to retain multiple experiments. These two pages evaluate built-in operations only and never run editor source.

## Algorithm workflow

- In **Dashboard**, select an algorithm, choose Encrypt or Decrypt, enter text and a key, and press the operation button. Hover over the output box to copy. Clear inputs clears both modes, the key, and the last output.
- In **Algorithm editor**, open Manage algorithms to create a named template or import a UTF-8 Python file as a separate algorithm. Enter a name to rename the current entry. Save revision checks syntax and signatures without running the source. Export draft downloads the text currently in the editor. Save drafts before navigating away.
- Revision history retains every distinct saved change, including resets. Load a revision to edit it, then save to make it current. Reset restores the original source for that entry, including the original imported source. Simultaneous saves from an older revision are rejected.
- Provide top-level synchronous functions `encrypt(message, key)` and `decrypt(ciphertext, key)`. Dashboard and Testing laboratory use two strings and UTF-8 encodable text output. Functional validation also supports bytes. Both modes accept the optional intermediate dictionary described above. The worker loads the saved source afresh for each operation and can import installed packages.
- In **Testing laboratory**, enter a plaintext, correct key, and distinct incorrect key, then run the suite. Add a known ciphertext for independent encryption and decryption checks where applicable. Round-trip checks also cover empty strings, Unicode, and punctuation. Incorrect-key behavior is an observation because different algorithms can return text or raise an error. The table reports UTF-8 byte counts and elapsed milliseconds including process startup. The timing plot uses the same measurements.

## Execution and storage

A subprocess is **not a security sandbox**. Only execute trusted local source. Code runs with your account's permissions and can access files, network resources, or create other processes. Each call has a three-second worker timeout. This limits the direct worker's runtime and does not constrain memory or terminate independently spawned children. Syntax validation cannot establish trust or correctness. Passing functional tests does not establish cryptographic security.

Algorithms and revisions are stored in plain text in `data/library.sqlite3`. Copy this file with the app stopped to back up the library. Dashboard inputs, keys and test results are held in the Streamlit session. The application uses no remote API and disables Streamlit usage reporting.

## Verify

From this directory, run `.\.venv\Scripts\python.exe -m pytest -q`. Tests use temporary databases. Runtime code lives in `cryptolab/`, reference sources in `cryptolab/examples/`, and the Streamlit entry point is `app.py`.
